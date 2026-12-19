"""One frozen first attempt per method and target. Failures remain in the denominator."""

import json, hashlib, random, secrets, sys, time, os
from pathlib import Path
from app.engine import available, generate, audit
from app.author import key
from app.search import index
from app.domain import RULES
from app.lessons import sample


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, row):
    tmp = path.with_suffix(".part")
    tmp.write_text(json.dumps(row, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


def run(dest):
    dest.mkdir(exist_ok=True, parents=True)
    path = dest / "manifest.json"
    base = Path("data")
    files = sorted(
        [
            *base.glob("first/*.json"),
            *base.glob("paired/*/*.json"),
            *base.glob("trials/*/*.json"),
            *base.glob("round_b/[0-9][0-9].json"),
        ]
    )
    bank = [json.loads(f.read_text()) for f in files]
    excluded = {key(r["rule"], r["args"]) for r in bank if "rule" in r}
    excluded.update(key(i, args) for i, r in enumerate(RULES) for args in r.examples)
    excluded.update(
        key(i, sample(i, 19000 + i + j * 7919)) for i in (4, 14, 17) for j in range(12)
    )
    model = "athena:4b"
    hashes = {
        f: sha(f)
        for f in (
            "app/author.py",
            "app/lessons.py",
            "app/domain.py",
            "app/engine.py",
            "app/search.py",
            "scripts/holdout.py",
        )
    }
    source = index().digest
    if path.exists():
        spec = json.loads(path.read_text())
        assert hashes == spec["code"] and spec["snapshot"] == source
    else:
        seed = secrets.randbits(28)
        rng = random.Random(seed)
        tasks = [
            dict(rule=i, variant=v, seed=rng.randint(200000, 2000000000))
            for i in range(18)
            for v in range(2)
        ]
        rng.shuffle(tasks)
        spec = dict(
            seed=seed,
            model=model,
            digest=available()[model],
            mode="Rerank",
            snapshot=source,
            code=hashes,
            created=time.time(),
            excluded=len(excluded),
            tasks=tasks,
            rubric="One attempt per task. Usable requires sufficient, unambiguous, feasible wording, four distinct choices, a single correct key and a consistent worked result. Missing outputs count as failures. Score correctness, completeness and clarity from 0 to 2. Difficulty by shortest path. Locked before inference. All 36 target combinations use known method families.",
        )
        save(path, spec)
    assert available()[model] == spec["digest"]
    review = []
    for j, t in enumerate(spec["tasks"]):
        out = dest / f"{j:02}.json"
        if out.exists():
            body = json.loads(out.read_text())
        else:
            try:
                body = generate(
                    t["rule"],
                    t["seed"],
                    model,
                    "Rerank",
                    variant=t["variant"],
                    banned=excluded,
                )
                assert key(body["rule"], body["args"]) not in excluded
                body["checks"] = audit(body, bank)
            except Exception as e:
                body = {"error": type(e).__name__, "reason": str(e)[:240]}
            save(out, body)
        if "error" in body:
            print("Failed", j, body, flush=True)
            continue
        bank.append(body)
        excluded.add(key(body["rule"], body["args"]))
        review.append(
            dict(id=j, stem=body["stem"], unit=body["unit"], options=body["options"])
        )
        save(dest / "student.json", review)
        print("Recorded", j + 1, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
