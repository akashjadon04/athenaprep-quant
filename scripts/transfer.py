"""First attempts for the distinct-method challenge. Supply a new directory for a new run."""

import json, sys, random, time
from pathlib import Path
from app.transfer import attempt
from app.engine import available
from .holdout import save, sha


def run(dest):
    model = "athena:9b"
    digest = available()[model]
    source = Path("data/transfer/briefs.json")
    cases = json.loads(source.read_text())
    tasks = list(range(len(cases)))
    random.Random(83472).shuffle(tasks)
    spec = dict(
        model=model,
        digest=digest,
        tasks=tasks,
        seed=835120,
        hashes={
            str(p): sha(p)
            for p in (source, "app/engine.py", "app/transfer.py", "scripts/transfer.py")
        },
        criteria="One attempt. Compare against pre-solved briefs, flag distorted or ambiguous wording, require four distinct choices, grade each step set for correctness, completeness and clarity 0–2. Require correctness 2 and total at least 5. Keep all failures. Difficulty from shortest independent route.",
    )
    dest.mkdir(exist_ok=True, parents=True)
    file = dest / "manifest.json"
    if file.exists():
        old = json.loads(file.read_text())
        old.pop("started")
        assert old == spec
    else:
        save(file, dict(**spec, started=time.time()))
    for i in tasks:
        path = dest / f"{i:02}.json"
        if path.exists():
            continue
        try:
            record = attempt(cases[i]["brief"], spec["seed"] + 2 * i, model)
        except Exception as e:
            record = dict(error=type(e).__name__, message=str(e)[:200])
        save(path, record)
        print(i, "error" if "error" in record else "recorded", flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
