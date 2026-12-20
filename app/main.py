import hashlib
import json
import os
import secrets
import threading
import time
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select, update

from . import lab, portal
from .db import (
    batches,
    current,
    engine,
    events,
    history,
    items,
    releases,
    revisions,
    slots,
)
from .domain import RULES, read_stem
from .editorial import canonical, copyedit, generate
from .engine import MODEL, available, extract
from .jobs import UnsupportedMix, digest, enqueue, prepare, save
from .lessons import parse, render
from .search import index


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Even a first validation must compare the reference snapshot. Prime the
    # cached index before accepting traffic, once per web process.
    await run_in_threadpool(index)
    yield


app = FastAPI(title="AthenaPrep · Editorial API", lifespan=lifespan)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
lock = threading.Lock()


@app.middleware("http")
async def restrict(request: Request, call_next):
    if (
        request.method not in ("GET", "HEAD", "OPTIONS")
        and request.headers.get("X-Athena") != "desk"
    ):
        return JSONResponse({"detail": "Expected the editorial client header"}, 403)
    response = await call_next(request)
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response


def role(req: Request):
    key = req.headers.get("X-Workspace-Key", "")
    for name in ("reviewer", "author", "student"):
        expected = os.getenv(name.upper() + "_KEY", "")
        if expected and secrets.compare_digest(expected.encode(), key.encode()):
            return name
    if os.getenv("LOCAL_DESK") == "1" and not key:
        return "reviewer"
    raise HTTPException(401, "Enter a workspace key")


def staff(user=Depends(role)):
    if user == "student":
        raise HTTPException(403, "Editorial access required")
    return user


def reviewer(user=Depends(staff)):
    if user != "reviewer":
        raise HTTPException(403, "Reviewer access required")
    return user


def getrow(conn, id, rev=None):
    stmt = current().where(items.c.id == id)
    if rev is not None:
        stmt = stmt.with_for_update(of=items)
    row = conn.execute(stmt).first()
    if not row:
        raise HTTPException(404, "Question not found")
    if rev is not None and row.revision != rev:
        raise HTTPException(409, "Revision changed. Refresh before continuing.")
    return row


def describe(row, full=False):
    b = row.body
    obj = {
        k: b[k]
        for k in ("topic", "level", "skill", "stem", "checks", "model", "unit", "seed")
    }
    obj["pipeline"] = b.get("pipeline", 1)
    if full:
        obj.update(b)
        obj["slot_id"] = row.slot
    obj.update(
        id=row.id,
        revision=row.revision,
        status=row.status,
        created=row.created,
        digest=row.digest,
    )
    return obj


@app.get("/health/live", include_in_schema=False)
def liveness():
    return {"status": "live"}


@app.get("/health/ready", include_in_schema=False)
def readiness():
    from sqlalchemy.exc import SQLAlchemyError

    try:
        with engine.connect() as conn:
            conn.execute(select(items.c.id).limit(1))
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Storage unavailable") from exc
    if not all(
        Path(p).is_file()
        for p in (
            "web/dist/index.html",
            "data/unseen/report.json",
            "data/transfer/report.json",
            "data/frontier/report.json",
            "data/runtime.json",
            "data/study.json",
        )
    ):
        raise HTTPException(503, "Missing interface or evidence")
    return {"status": "ready"}


class QueryNote(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    query: str = Field(min_length=8, max_length=400)


reference_lanes = threading.BoundedSemaphore(2)


@app.post("/api/reference")
def find_reference(body: QueryNote, user=Depends(staff)):
    from .reference import recommend

    if not reference_lanes.acquire(blocking=False):
        raise HTTPException(429, "Reference search busy", headers={"Retry-After": "2"})
    try:
        return recommend(body.query)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(503, "Reference configuration needs recalibration") from exc
    finally:
        reference_lanes.release()


@app.get("/api/scope")
def scope_report(user=Depends(staff)):
    return json.loads(Path("data/scope/report.json").read_text())


@app.get("/api/qualification")
def qualification(user=Depends(staff)):
    path = Path("data/qualification/report.json")
    if not path.is_file():
        return None
    return Response(content=path.read_bytes(), media_type="application/json")


@app.get("/api/field-study")
def field_study(user=Depends(staff)):
    # Never expose keys, blind responses or research material to student clients.
    paths = {
        k: Path("data") / k / "report.json"
        for k in ("atlas", "inspection", "reserve", "papers", "hard")
    }
    result = {k: json.loads(p.read_text()) for k, p in paths.items() if p.is_file()}
    if "hard" in result and not result["hard"].get("levels"):
        del result["hard"]
    return result


@app.get("/api/desk")
def desk(user=Depends(staff)):
    with engine.connect() as conn:
        public_fields = (
            "topic",
            "level",
            "skill",
            "stem",
            "checks",
            "model",
            "unit",
            "seed",
        )
        projection = func.jsonb_build_object(
            *[entry for k in public_fields for entry in (k, revisions.c.body[k])],
            "pipeline",
            func.coalesce(revisions.c.body["pipeline"].as_integer(), 1),
        ).label("body")
        questions = [
            describe(r)
            for r in conn.execute(
                current()
                .with_only_columns(items, projection, revisions.c.digest)
                .order_by(items.c.id.desc())
            )
        ]
        runs = [
            dict(r)
            for r in conn.execute(
                select(batches).order_by(batches.c.id.desc()).limit(50)
            ).mappings()
        ]
        grouped = {run["id"]: [] for run in runs}
        if grouped:
            for slot in conn.execute(
                select(slots)
                .where(slots.c.batch.in_(grouped))
                .order_by(slots.c.position)
            ).mappings():
                grouped[slot["batch"]].append(dict(slot))
        for run in runs:
            run["config"].pop("_routes", None)
            run["slots"] = grouped[run["id"]]
        catalog = (
            conn.execute(select(releases).order_by(releases.c.id.desc()))
            .mappings()
            .all()
        )
    from fastapi.encoders import jsonable_encoder

    return JSONResponse(
        dict(
            questions=[{**q, "created": q["created"].isoformat()} for q in questions],
            runs=jsonable_encoder(runs),
            releases=jsonable_encoder(catalog),
            user=user,
        )
    )


@app.get("/api/models")
def models(user=Depends(staff)):
    return {"models": list(available()), "default": MODEL}


@app.get("/api/skills")
def skills(user=Depends(staff)):
    return lab.skills()


@app.get("/api/practice")
def practice(user=Depends(staff)):
    return lab.inventory()


@app.post("/api/practice/score")
def score(data: lab.Attempt, user=Depends(staff)):
    return lab.grade(data)


@app.post("/api/workbench")
def workbench(data: lab.TestEdit, user=Depends(staff)):
    return lab.experiment(data)


@app.get("/api/study")
def collection(user=Depends(staff)):
    return Response(
        content=Path("data/study.json").read_bytes(), media_type="application/json"
    )


@app.get("/api/benchmark")
def benchmark(user=Depends(staff)):
    path = Path("data/unseen/report.json")
    if not path.is_file():
        raise HTTPException(
            503, "The independent scoring report has not been generated."
        )
    return Response(content=path.read_bytes(), media_type="application/json")


# Per web process. Bound both active work and waiters so FastAPI keeps threads
# available for health checks, progress polling and the rest of the desk.
preview_capacity = int(os.environ.get("ATHENA_PREVIEW_LANES", "2"))
if not 1 <= preview_capacity <= 4:
    raise ValueError("ATHENA_PREVIEW_LANES must be between one and four")
preview_waiting = threading.BoundedSemaphore(preview_capacity + 4)
preview_active = threading.BoundedSemaphore(preview_capacity)


class Reference(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    key: int = Field(ge=0, le=1000000000, strict=True)
    solution: str = Field(min_length=16, max_length=900)
    distractors: list[int] = Field(min_length=3, max_length=3)


class Preview(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    brief: str = Field(min_length=20, max_length=700)
    reference: Reference | None = None
    model: Literal["athena:4b", "athena:9b"]


@app.post("/api/transfer")
def preview(data: Preview, user=Depends(staff)):
    from .open_guard import attempt

    if not preview_waiting.acquire(blocking=False):
        raise HTTPException(
            429, "The generation queue is full", headers={"Retry-After": "20"}
        )
    entered = time.monotonic()
    acquired = False
    try:
        acquired = preview_active.acquire(timeout=300)
        if not acquired:
            raise HTTPException(
                503, "Generation queue timed out", headers={"Retry-After": "20"}
            )
        waited = time.monotonic() - entered
        if data.model not in available():
            raise HTTPException(409, "Local model unavailable")
        try:
            seed = secrets.randbelow(2**30)
            ref = data.reference
            if ref:
                from .guided import generate as guided_question
                from .options import distinct

                if (
                    len(set([ref.key, *ref.distractors])) != 4
                    or min(ref.distractors) < 0
                    or max(ref.distractors) > 10**9
                ):
                    raise HTTPException(
                        422,
                        "Supply four different nonnegative integers up to one billion.",
                    )
                draft = guided_question(data.brief, ref.key, seed, data.model)
                draft["proposed"] = draft["options"]
                draft["options"], draft["key"] = distinct(
                    draft["options"], ref.key, ref.distractors, seed
                )
                draft["steps"] = [ref.solution]
                draft["flags"] = [
                    "Author-supplied solution. Confirm that the generated wording preserves every condition."
                ]
            else:
                draft = attempt(data.brief, seed, data.model)
                draft["inference"] = dict(
                    queue_seconds=round(waited, 3),
                    calls=[
                        {
                            k: r[k]
                            for k in (
                                "role",
                                "started",
                                "finished",
                                "tokens",
                                "eval_ns",
                                "done",
                                "prompt_hash",
                            )
                        }
                        for r in draft["trace"]
                    ],
                )
                draft["review_required"] = True
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(
                422,
                "The draft failed its wording or exact arithmetic checks. No item was saved.",
            ) from exc
        except Exception as exc:
            raise HTTPException(
                502, "Local inference failed. Nothing was saved."
            ) from exc
        draft.pop("trace")
        return draft
    finally:
        if acquired:
            preview_active.release()
        preview_waiting.release()


@app.get("/api/transfer")
def transfer(user=Depends(staff)):
    path = Path("data/transfer/report.json")
    if not path.is_file():
        raise HTTPException(503, "The new-method challenge is still being graded.")
    result = json.loads(path.read_text())
    for study in ("blind", "prospective", "extended", "holdback", "frontier"):
        report = Path("data") / study / "report.json"
        if report.is_file():
            result["arms"].append(json.loads(report.read_text()))
    return result


@app.get("/api/runtime")
def runtime_evidence(user=Depends(staff)):
    return Response(
        content=Path("data/runtime.json").read_bytes(), media_type="application/json"
    )


@app.get("/api/evaluation")
def scorecard(user=Depends(staff)):
    return Response(content=cached_scorecard(), media_type="application/json")


@lru_cache
def cached_scorecard():
    return json.dumps(evaluation(), ensure_ascii=False).encode()


def evaluation(user=None):
    def load(name):
        return json.loads((Path("data") / (name + ".json")).read_text())

    report = load("scorecard")
    labels = {r["id"]: r for r in load("audit")}
    for example in report["first"]:
        raw = load("first/" + example["file"])
        example.update(
            label=labels[int(example["file"])],
            target=raw["level"],
            equation=raw["steps"][1],
        )
    report["queries"] = load("retrieval")["held"]
    report["cases"] = load("challenge")
    report["comparisons"] = load("comparisons")
    for record in report["comparisons"]:
        variants = []
        for mode in ("Off", "Hybrid"):
            raw = load(f"paired/{mode}/{record['rule']:02}")
            variants.append(
                {
                    "mode": mode,
                    "stem": raw["stem"],
                    "flags": raw["checks"]["flags"],
                    "equation": raw["steps"][1],
                    "cards": [
                        c["id"] for c in (raw.get("evidence") or {}).get("cards", [])
                    ],
                }
            )
        record.update(variants=variants, skill=raw["skill"])
    return report


@app.get("/api/samples")
def samples(user=Depends(staff)):
    return Response(
        content=Path("data/samples.json").read_bytes(), media_type="application/json"
    )


@app.get("/api/items/{id}")
def detail(id: int, user=Depends(staff)):
    with engine.connect() as conn:
        from .certify import verify

        row = getrow(conn, id)
        obj = describe(row, True)
        fresh = verify(row.body, [])
        obj["checks"] = {
            **obj["checks"],
            **fresh,
            "nearest": obj["checks"].get("nearest"),
            "flags": list(dict.fromkeys(obj["checks"]["flags"] + fresh["flags"])),
        }

        from .hints import PROMPTS

        obj["method_hint"] = PROMPTS[obj["rule"]]
        obj["blueprint"] = RULES[obj["rule"]].render(obj["args"])
        obj["validation_route"] = "grammar" if read_stem(obj["stem"]) else "reader"
        if obj["pipeline"] == 2:
            obj["validation_route"] = (
                "grammar" if parse(canonical(obj["stem"])) else "unsupported"
            )
            original = json.loads(obj["trace"]["writer"]["response"])
            obj["blueprint"] = render(
                obj["rule"],
                obj["args"],
                obj["variant"],
                original["name"],
                original["context"],
            )
            if obj.get("edition"):
                obj["blueprint"] = copyedit(obj["blueprint"])
        method = obj.get("reading", {}).get("method", -1)
        obj["observed_method"] = (
            RULES[method].name if 0 <= method < len(RULES) else "No matching method"
        )
        obj["history"] = (
            conn.execute(
                select(events).where(events.c.item == id).order_by(events.c.id.desc())
            )
            .mappings()
            .all()
        )
        obj["versions"] = (
            conn.execute(
                select(
                    revisions.c.revision, revisions.c.body["stem"].astext.label("stem")
                )
                .where(revisions.c.item == id)
                .order_by(revisions.c.revision.desc())
            )
            .mappings()
            .all()
        )
        return obj


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Batch(Command):
    grid: list[int] = Field(min_length=9, max_length=9)
    mode: Literal["Hybrid", "Dense", "BM25", "Rerank"]
    model: str
    skill: int | None = Field(default=None, ge=0, le=17)
    variant: Literal[0, 1] | None = None
    focus: str = Field(max_length=180, default="")
    key: str = Field(min_length=8, max_length=80)


@app.post("/api/batches")
def batch(body: Batch, user=Depends(staff)):
    if min(body.grid) < 0 or not 1 <= sum(body.grid) <= 48:
        raise HTTPException(422, "Choose between 1 and 48 questions")
    if body.skill is not None and body.grid[body.skill // 2] != sum(body.grid):
        raise HTTPException(422, "Skill and difficulty grid disagree")
    if body.model not in available():
        raise HTTPException(409, "Selected model unavailable")
    try:
        return {"id": enqueue(body.key, body.model_dump(exclude={"key"}))}
    except UnsupportedMix as e:
        raise HTTPException(422, str(e))
    except ValueError as e:
        raise HTTPException(409, str(e))


@app.post("/api/batches/{id}/{action}")
def change_batch(id: int, action: Literal["resume", "cancel"], user=Depends(staff)):
    resume = action == "resume"
    states = ["failed", "cancelled"] if resume else ["running", "queued"]
    with engine.begin() as conn:
        changed = conn.execute(
            update(slots)
            .where(slots.c.batch == id, slots.c.status.in_(states))
            .values(
                status="queued" if resume else "cancelled",
                lease=None,
                error=None,
                attempt=slots.c.attempt + 1 if not resume else 0,
            )
        )
        if not changed.rowcount:
            raise HTTPException(409, "No eligible slots")
        return {"updated": changed.rowcount}


class Revision(Command):
    revision: int
    digest: str
    reason: str = Field(min_length=3, max_length=500)


class Edit(Revision):
    stem: str = Field(min_length=10, max_length=1200)
    options: list[str] = Field(min_length=4, max_length=4)
    key: int = Field(ge=0, le=3)
    hint: str = Field(max_length=600)
    repair: bool = False


def expected(row, command):
    if row.digest != command.digest:
        raise HTTPException(409, "Stale question")


@app.post("/api/items/{id}/edit")
def edit(id: int, cmd: Edit, user=Depends(staff)):
    with engine.connect() as conn:
        row = getrow(conn, id)
        expected(row, cmd)
    body = row.body
    if any(len(o) > 48 for o in cmd.options):
        raise HTTPException(422, "Option too long")
    with lock:
        try:
            if cmd.repair:
                if body.get("repaired"):
                    raise HTTPException(
                        409, "Already regenerated. Use manual revision."
                    )
                body = generate(
                    body["rule"],
                    body["seed"] + 1000,
                    body["model"],
                    body["mode"],
                    cmd.reason,
                    body["args"],
                    variant=body.get("variant", 0),
                )
                body["repaired"] = True
            else:
                if body["stem"] != cmd.stem:
                    if body.get("pipeline") == 2:
                        reading, trace = {}, dict(seconds=0, route="closed grammar")
                    elif read_stem(cmd.stem):
                        reading, trace = {}, dict(seconds=0, route="controlled grammar")
                    else:
                        reading, trace = extract(cmd.stem, body["model"])
                    body.update(
                        reading=reading,
                        read_hash=hashlib.sha256(cmd.stem.encode()).hexdigest(),
                    )
                    body["trace"]["reader"] = trace
                if "option_notes" in body and cmd.options != body["options"]:
                    previous = dict(zip(body["options"], body["option_notes"]))
                    body["option_notes"] = [
                        previous.get(o, "Edited choice") for o in cmd.options
                    ]
                body.update(cmd.model_dump(include={"stem", "hint", "options", "key"}))
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                502, "Inference failed. Draft preserved. " + type(e).__name__
            )
        with engine.begin() as conn:
            row = getrow(conn, id, cmd.revision)
            expected(row, cmd)
            status = prepare(conn, body, id)
            save(
                conn,
                body,
                id,
                row.revision + 1,
                status,
                user,
                "repaired" if cmd.repair else "edited",
                reason=cmd.reason,
            )
    return {"status": status}


class Decision(Revision):
    action: Literal["approved", "rejected", "withdrawn", "review"]
    answer: int = Field(ge=-1, le=3)
    level: Literal["Easy", "Medium", "Hard"]
    grades: list[int] = Field(min_length=3, max_length=3)


@app.post("/api/items/{id}/decision")
def decision(id: int, cmd: Decision, user=Depends(reviewer)):
    with engine.begin() as conn:
        row = getrow(conn, id, cmd.revision)
        expected(row, cmd)
        allowed = {
            "held": ["rejected", "approved"],
            "review": ["approved", "rejected"],
            "approved": ["withdrawn"],
            "rejected": ["review"],
            "withdrawn": ["review"],
        }
        if cmd.action not in allowed[row.status]:
            raise HTTPException(409, "Status changed. Refresh to continue.")
        if cmd.action == "approved":
            if (
                cmd.answer != row.body["key"]
                or min(cmd.grades) < 0
                or max(cmd.grades) > 2
                or cmd.grades[0] != 2
                or sum(cmd.grades) < 5
            ):
                raise HTTPException(409, "Check the answer and explanation grades")
            # Also check against the bank as it stands at the decision time.
            verification = dict(row.body)
            prepare(conn, verification, id)
            if (
                set(row.body["checks"]["flags"]) | set(verification["checks"]["flags"])
            ) - {"Similar wording"}:
                raise HTTPException(409, "Resolve the validation flags first")
        conn.execute(items.update().where(items.c.id == id).values(status=cmd.action))
        history(
            conn,
            id,
            row.revision,
            user,
            cmd.action,
            **cmd.model_dump(exclude={"action", "revision"}),
        )
        if cmd.action == "review":
            updated = prepare(conn, row.body, id)
            save(
                conn,
                row.body,
                id,
                row.revision + 1,
                updated,
                user,
                "reopened",
            )
    return {"status": updated if cmd.action == "review" else cmd.action}


def recertify(rows):
    """Re-evaluate the immutable collection, including cross-item collisions."""
    from .certify import verify

    seen = []
    for row in rows:
        flags = set(verify(row.body, seen)["flags"]) - {"Similar wording"}
        if flags or digest(row.body) != row.digest:
            raise HTTPException(
                409,
                f"Question {row.id} needs review. "
                + ", ".join(sorted(flags or {"Record changed"})),
            )
        seen.append(row.body)


class ReleaseSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ids: list[Annotated[int, Field(strict=True)]] = Field(default_factory=list, strict=True)


@app.post("/api/releases")
def publish(selection: ReleaseSelection | None = None, user=Depends(reviewer)):
    selected = selection is not None and "ids" in selection.model_fields_set
    ids = selection.ids if selected else None
    if ids is not None and (
        not ids or len(set(ids)) != len(ids) or any(not 0 < id <= 2_147_483_647 for id in ids)
    ):
        raise HTTPException(422, "Select distinct approved question IDs")
    query = current().where(items.c.status == "approved")
    if ids is not None:
        query = query.where(items.c.id.in_(ids))
    with engine.begin() as conn:
        rows = conn.execute(
            query.order_by(items.c.id).with_for_update(of=items)
        ).all()
        if ids is not None:
            by_id = {row.id: row for row in rows}
            if len(by_id) != len(ids):
                raise HTTPException(409, "One or more selected questions are not approved")
            rows = [by_id[id] for id in ids]
        if not rows:
            raise HTTPException(409, "No approved questions")
        recertify(rows)
        manifest = [dict(id=r.id, revision=r.revision, digest=r.digest) for r in rows]
        sha = digest(manifest)
        from sqlalchemy.dialects.postgresql import insert

        conn.execute(
            insert(releases)
            .values(manifest=manifest, digest=sha, actor=user)
            .on_conflict_do_nothing()
        )
    return {"digest": sha}


def export_row(row, student):
    fields = (
        ["stem", "options", "unit"]
        if student
        else ["stem", "options", "unit", "key", "steps", "skill", "level", "evidence"]
    )
    return {"id": row.id, **{k: row.body[k] for k in fields}}


@app.get("/api/releases/{id}/{audience}/{fmt}")
def download(
    id: int,
    audience: Literal["student", "instructor"],
    fmt: Literal["pdf", "json"],
    user=Depends(role),
):
    if user == "student" and audience != "student":
        raise HTTPException(403, "Instructor access required")
    with engine.begin() as conn:
        release = conn.execute(select(releases).where(releases.c.id == id)).first()
        manifest = release.manifest if release else None
        if not manifest:
            raise HTTPException(404, "Unknown release")
        if digest(manifest) != release.digest:
            raise HTTPException(409, "Invalid release manifest")
        rows = conn.execute(
            current()
            .where(items.c.id.in_([m["id"] for m in manifest]))
            .order_by(items.c.id)
            .with_for_update(of=items)
        ).all()
        withdrawal = conn.scalar(
            select(events.c.id)
            .where(
                events.c.item.in_([r.id for r in rows]),
                events.c.action == "withdrawn",
                events.c.created >= release.created,
            )
            .limit(1)
        )
        by_id = {row.id: row for row in rows}
        ordered = [by_id.get(m["id"]) for m in manifest]
        if (
            withdrawal
            or len(by_id) != len(manifest)
            or any(
                r is None
                or r.status != "approved"
                or r.digest != m["digest"]
                or r.revision != m["revision"]
                for r, m in zip(ordered, manifest)
            )
        ):
            raise HTTPException(
                409, "An item was revised or withdrawn. Create a new release."
            )
        recertify(ordered)
        data = [export_row(r, audience == "student") for r in ordered]
    headers = {
        "Content-Disposition": f"attachment; filename=athena-{id}-{audience}.{fmt}"
    }
    if fmt == "pdf":
        from .release_pdf import as_pdf

        return Response(as_pdf(data, id, audience), media_type="application/pdf", headers=headers)
    return JSONResponse(data, headers=headers)


app.include_router(portal.router, dependencies=[Depends(staff)])


@app.get("/sample-question-paper.html", include_in_schema=False)
@app.get("/sample-answer-booklet.html", include_in_schema=False)
@app.get("/sample-question-paper.pdf", include_in_schema=False)
@app.get("/sample-answer-booklet.pdf", include_in_schema=False)
def paper_sample(request: Request):
    return FileResponse(Path("docs") / request.url.path.rsplit("/", 1)[-1])


if Path("web/dist").is_dir():
    app.mount("/", StaticFiles(directory="web/dist", html=True), name="web")
