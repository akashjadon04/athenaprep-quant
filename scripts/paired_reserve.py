"""Run the candidate on exactly the same model transcripts. No access to grading inputs."""

from pathlib import Path
import json
import sys
import time
from app.checked_open import improve
from scripts.holdout import save, sha


def run(base, dest):
    texts = json.loads((base / "briefs.json").read_text())
    first = base / "original"
    original = json.loads((first / "manifest.json").read_text())
    assert sha(base / "briefs.json") == original["inputs"]
    dest.mkdir(parents=True, exist_ok=True)
    manifest = dest / "manifest.json"
    code = {
        s: sha(s)
        for s in [
            "app/refinery.py",
            "app/checked_open.py",
            "app/open_math.py",
            "app/calculator.py",
            "app/count_bounds.py",
            "scripts/paired_reserve.py",
        ]
    }
    if manifest.exists():
        existing = json.loads(manifest.read_text())
        assert existing["code"] == code and existing["input"] == sha(
            first / "manifest.json"
        )
    else:
        save(
            manifest,
            dict(epoch=time.time(), code=code, input=sha(first / "manifest.json")),
        )
    for i in original["tasks"]:
        raw = first / f"{i:02}.json"
        out = dest / raw.name
        if out.exists():
            continue
        deadline = time.monotonic() + 1800
        while not raw.is_file():
            if time.monotonic() > deadline:
                raise TimeoutError("Baseline stopped")
            time.sleep(3)
        draft = json.loads(raw.read_text())
        trace = list(draft["trace"])
        try:
            improved = improve(
                texts[i], original["seed"] + i * 10, original["model"], draft, trace
            )
        except Exception as exc:
            improved = dict(
                error=type(exc).__name__, message=str(exc)[:180], trace=trace
            )
        improved["source_hash"] = sha(raw)
        save(out, improved)
        print(i, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
