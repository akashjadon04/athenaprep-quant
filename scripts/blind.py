"""Freeze a full run. Only a plain string ever crosses into the author."""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random

from app.engine import available
from app.open_math import attempt
from scripts.holdout import save, sha

CODE = [
    "app/open_math.py",
    "app/calculator.py",
    "app/count_bounds.py",
    "app/engine.py",
    "scripts/blind.py",
]


def run(source, dest):
    texts = json.loads((source / "briefs.json").read_text())
    assert all(type(t) is str and 20 <= len(t) <= 700 for t in texts)
    assert len(set(texts)) == len(texts)
    tasks = list(range(len(texts)))
    Random(10473).shuffle(tasks)
    model = "athena:9b"
    hashes = {p: sha(p) for p in CODE}
    spec = {
        "tasks": tasks,
        "model": model,
        "digest": available()[model],
        "seed": 95831,
        "hashes": hashes,
        "inputs": sha(source / "briefs.json"),
        "rubric": sha(source / "levels.json"),
        "parallel": 2,
        "criteria": "One pipeline invocation per brief. Up to two calls per stage on validation errors. Blind third solve on disagreement. Count every failure. Check the key with an offline solution only after generating, require four distinct options, unique meaning, preserved constraints, correct teaching and calculation, no unresolved flags. Grade difficulty against precommitted routes on every assignment.",
    }
    dest.mkdir(parents=True, exist_ok=True)
    manifest = dest / "manifest.json"
    if manifest.exists():
        old = json.loads(manifest.read_text())
        old.pop("started")
        assert old == spec
    else:
        save(manifest, dict(**spec, started=time.time()))

    def record(i):
        path = dest / f"{i:02}.json"
        if path.exists():
            return
        trace = []
        try:
            item = attempt(texts[i], spec["seed"] + 10 * i, model, trace)
        except Exception as exc:  # noqa: BLE001 - retain every failed assignment in the denominator
            item = {
                "error": type(exc).__name__,
                "message": str(exc)[:180],
                "trace": trace,
            }
        save(path, item)
        print(i, len(trace), item.get("error", "recorded"), flush=True)

    with ThreadPoolExecutor(max_workers=spec["parallel"]) as workers:
        list(workers.map(record, tasks))


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
