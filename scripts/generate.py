"""Freeze model trials and paired test runs. Existing files are never silently overwritten."""

import json
import sys
from pathlib import Path

from app.domain import RULES, parameters
from app.engine import available, legacy_generate


def frozen(path, i, seed, model, mode, **kw):
    if path.exists():
        return json.loads(path.read_text())
    result = legacy_generate(i, seed, model, mode, **kw)
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    tmp.replace(path)
    print(path, result["checks"]["flags"], result["stem"], flush=True)
    return result


def run(model, scope):
    if model not in available():
        raise SystemExit("Model is not installed: " + model)
    base = Path("data")
    if scope == "trial":
        for n, i in enumerate([4, 0, 3, 7, 9, 10, 12, 15, 17]):
            frozen(
                base / "trials" / model.replace(":", "-") / f"{n}.json",
                i,
                900 + n,
                model,
                "Hybrid",
                args=list(RULES[i].examples[0]),
            )
        return
    seen = set()
    for n in range(36):
        i = n % 18
        seed = 211 + n
        while (i, tuple(parameters(i, seed))) in seen:
            seed += 191
        seen.add((i, tuple(parameters(i, seed))))
        frozen(base / "first" / f"{n:02}.json", i, seed, model, "Hybrid")
    for i in range(18):
        for mode in ("Off", "Hybrid"):
            frozen(base / "paired" / mode / f"{i:02}.json", i, 440 + i, model, mode)


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
