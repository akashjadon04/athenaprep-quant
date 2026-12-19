"""Prospective test of the pre-publication choice guard."""

import json, sys, time
from pathlib import Path
from itertools import permutations
from math import log2
from app.engine import available
from app.guided import generate
from app.options import distinct
from .holdout import save, sha


def cover(width):
    if width < 2:
        return 1
    return cover(width - 1) + cover(width - 2)


def verified():
    return [
        12 * 16 // 2,
        log2(128),
        5000 * 21 // 100,
        next(n for n in range(1, 217) if n % 12 == n % 18 == 0),
        next(2 * n for n in range(1, 14) if n * n + 25 == 169),
        next(n for n in range(4, 100, 4) if n + 12 == 2 * (n // 4 + 12)),
        5 * (5**2 - 2) - 5,
        next(n for n in range(1, 80) if sum(range(n)) == 78),
        sum(7 * t % 400 == 5 * t % 400 == 0 for t in range(1, 1501)),
        cover(8),
        sum(sum(j == x for j, x in enumerate(p)) == 2 for p in permutations(range(5))),
        next(w for w in range(1, 10) if 600 - (30 - 2 * w) * (20 - 2 * w) == 264),
    ]


def run(dest):
    dest.mkdir(exist_ok=True, parents=True)
    source = "data/final/briefs.json"
    briefs = json.loads(Path(source).read_text())
    assert verified() == [b["answer"] for b in briefs]
    model = "athena:4b"
    spec = dict(
        tasks=list(range(12)),
        model=model,
        digest=available()[model],
        seed=436718,
        hashes={
            f: sha(f)
            for f in (
                source,
                "app/engine.py",
                "app/guided.py",
                "scripts/final_types.py",
                "app/options.py",
            )
        },
        criteria="New assessment briefs. Existing operations may recur. Four per level, one attempt per brief, missing records count as failures. Use the verified key and original reference derivation. The model writes the stem, proposes distractors and independently classifies from stem only. Count any change of meaning as failure. Keep proposed choices before filtering.",
    )
    m = dest / "manifest.json"
    if m.exists():
        old = json.loads(m.read_text())
        old.pop("started")
        assert old == spec
    else:
        save(m, dict(**spec, started=time.time()))
    for i, case in enumerate(briefs):
        p = dest / f"{i:02}.json"
        if p.exists():
            continue
        try:
            r = generate(case["brief"], case["answer"], spec["seed"] + i * 2, model)
            r["proposed"] = r["options"]
            r["proposal_flags"] = r["flags"]
            r["options"], r["key"] = distinct(
                r["proposed"], case["answer"], case["alternates"], i + 400
            )
            r["steps"] = [case["note"]]
            r["flags"] = []
        except Exception as exc:
            r = dict(error=type(exc).__name__, message=str(exc)[:210])
        save(p, r)
        print(i, "error" if "error" in r else "recorded", flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
