"""Second arm. The first 24 are replays, the last 12 are new to both arms."""

import json, random, sys, time
from pathlib import Path
from app.engine import available
from app.guided import generate
from .holdout import sha, save
from .oracles import answers

files = ["data/transfer/briefs.json", "data/guided/extra.json"]


def examples():
    cases = sum([json.loads(Path(f).read_text()) for f in files], [])
    values = answers()
    assert len(cases) == len(values) == 36
    for i, case in enumerate(cases):
        assert values[i] == case["answer"], (i, values[i], case["answer"])
    return cases


def run(dest):
    cases = examples()
    model = "athena:4b"
    tasks = list(range(len(cases)))
    random.Random(54534).shuffle(tasks)
    spec = dict(
        tasks=tasks,
        model=model,
        digest=available()[model],
        seed=112419,
        hashes={
            p: sha(p)
            for p in [
                *files,
                "scripts/guided.py",
                "app/guided.py",
                "app/engine.py",
                "scripts/oracles.py",
            ]
        },
        criteria="One attempt per brief, missing results fail. Require four distinct choices, fidelity to all facts and target, correct answer. Explanations are prewritten reference solutions. Classification sees only the generated stem. Report the last twelve new methods separately.",
    )
    dest.mkdir(exist_ok=True, parents=True)
    m = dest / "manifest.json"
    if m.exists():
        old = json.loads(m.read_text())
        old.pop("started")
        assert old == spec
    else:
        save(m, dict(**spec, started=time.time()))
    for i in tasks:
        path = dest / f"{i:02}.json"
        if path.exists():
            continue
        case = cases[i]
        try:
            result = generate(
                case["brief"], case["answer"], spec["seed"] + i * 2, model
            )
            result["steps"] = [case["note"]]
        except Exception as e:
            result = dict(error=type(e).__name__, message=str(e)[:200])
        save(path, result)
        print(i, "error" if "error" in result else "recorded", flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
