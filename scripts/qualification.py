"""Run a separate 120-slot cohort using two real workers in an isolated schema."""

from collections import Counter
from pathlib import Path
import json, os, secrets, subprocess, sys, time
from sqlalchemy import select, create_engine
from sqlalchemy.engine import make_url

OUT = Path("data/qualification")
PLANS = [
    [0, 0, 14, 0, 0, 13, 0, 0, 13],
    [0, 0, 13, 0, 0, 14, 0, 0, 13],
    [0, 0, 13, 0, 0, 13, 0, 0, 14],
]


def store(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


def measure():
    from app import db, jobs
    from app.certify import recover
    from app.author import key
    from scripts.hard_audit import solve
    from fractions import Fraction

    db.meta.create_all(db.engine)
    previous = [
        q
        for name in ("first", "report")
        for q in json.loads(Path("data/hard/" + name + ".json").read_text())["rows"]
    ]
    # Do not reuse a prior numerical situation. The archive stores just the
    # fields consumed by the duplicate check, never an artificial approval.
    with db.engine.begin() as conn:
        for r in previous:
            i, args, v = recover(r["stem"], True)
            jobs.insert_item(
                conn,
                dict(stem=r["stem"], rule=i, args=args, variant=v),
                None,
                "qualification archive",
                "held",
            )
    batches = [
        jobs.enqueue(
            f"hard-cohort-{j}",
            dict(
                grid=grid,
                model="athena:4b",
                mode="Rerank",
                focus="Indian logistics, manufacturing and retail",
                skill=None,
                variant=None,
            ),
        )
        for j, grid in enumerate(PLANS)
    ]
    start = time.monotonic()
    result = dict(
        assigned=120,
        reference_bank=len(previous),
        grid=PLANS,
        model="athena:4b",
        workers=2,
        rows=[],
        peak=0,
    )
    workers = [subprocess.Popen([sys.executable, "-m", "app.jobs"]) for _ in range(2)]
    seen = set()
    try:
        while time.monotonic() - start < 3600:
            assert all(w.poll() is None for w in workers)
            with db.engine.connect() as conn:
                slots = conn.execute(select(db.slots).order_by(db.slots.c.id)).all()
                states = Counter(s.status for s in slots)
                result["peak"] = max(result["peak"], states["running"])
                new = [s.id for s in slots if s.status == "done" and s.id not in seen]
                for row in conn.execute(
                    db.current()
                    .where(db.items.c.slot.in_(new))
                    .order_by(db.items.c.slot)
                ):
                    b = row.body
                    tested = []
                    for q in b.get("collisions", []) + [b]:
                        answer = solve(q["stem"])
                        opts = list(map(Fraction, q["options"]))
                        correct = (
                            len(set(opts)) == 4
                            and opts.count(answer) == 1
                            and opts[q["key"]] == answer
                        )
                        checks = q["checks"]
                        tested.append(
                            dict(
                                seed=q["seed"],
                                stem=q["stem"],
                                choices=q["options"],
                                unit=q["unit"],
                                expected=str(answer),
                                proposed=q["key"],
                                correct=correct,
                                flags=checks["flags"],
                                similarity=(checks.get("nearest") or {}).get("score"),
                                tokens=[
                                    q["trace"][k]["tokens"]
                                    for k in ("writer", "reader")
                                ],
                                steps=q["steps"],
                                difficulty=q["level"],
                                reason=q["level_reason"],
                                variant=q["variant"],
                                method=q["rule"],
                                topic=q["topic"],
                            )
                        )
                    seen.add(row.slot)
                    result["rows"].append(
                        dict(
                            slot=row.slot,
                            digest=row.digest,
                            attempts=tested,
                            status=row.status,
                        )
                    )
            rows = result["rows"]
            result.update(
                seconds=round(time.monotonic() - start, 1),
                progress=dict(states),
                completed=len(rows),
                first_clear=sum(not r["attempts"][0]["flags"] for r in rows),
                clear=sum(r["status"] == "review" for r in rows),
                correct=sum(r["attempts"][-1]["correct"] for r in rows),
                drafts=sum(len(r["attempts"]) for r in rows),
            )
            store(OUT / "report.json", result)
            if new:
                print(
                    result["seconds"],
                    len(rows),
                    dict(states),
                    result["clear"],
                    flush=True,
                )
            if states["done"] + states["failed"] == 120:
                result["errors"] = [s.error for s in slots if s.error]
                store(OUT / "report.json", result)
                break
            time.sleep(2)
        else:
            raise TimeoutError()
    finally:
        for w in workers:
            w.terminate()
        for w in workers:
            w.wait(timeout=45)
    assert (
        result["completed"] == 120
        and result["correct"] >= 119
        and result["clear"] >= 119
    )


def run():
    assert not (OUT / "report.json").exists(), (
        "Preserve the original run. Choose an empty output directory."
    )
    OUT.mkdir(exist_ok=True)
    url = make_url(os.environ["DATABASE_URL"])
    schema = "qualification_" + secrets.token_hex(8)
    engine = create_engine(url)
    with engine.begin() as c:
        c.exec_driver_sql("CREATE SCHEMA " + schema)
    scoped = url.update_query_dict({"options": "-csearch_path=" + schema})
    try:
        subprocess.run(
            [
                sys.executable,
                "-c",
                "from scripts.qualification import measure; measure()",
            ],
            env=dict(
                os.environ, DATABASE_URL=scoped.render_as_string(hide_password=False)
            ),
            check=True,
        )
    finally:
        with engine.begin() as c:
            c.exec_driver_sql("DROP SCHEMA " + schema + " CASCADE")


if __name__ == "__main__":
    run()
