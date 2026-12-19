"""Short unassisted diagnostic. Writer never reads the independent score sheet."""

from pathlib import Path
import hashlib, json, sys
from app.checked_open import attempt
from scripts.challenge_batch import write


def run(folder):
    prompts = folder / "briefs.json"
    inputs = json.loads(prompts.read_text())
    digest = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    policy = {
        s: digest(s)
        for s in (
            "app/checked_open.py",
            "app/refinery.py",
            "app/open_math.py",
            "scripts/field_sample.py",
        )
    }
    protocol = dict(
        inputs=digest(prompts),
        policy=policy,
        count=len(inputs),
        model="athena:4b",
        seed=680135,
    )
    lock = folder / "protocol.json"
    if not lock.exists():
        write(lock, protocol)
    assert json.loads(lock.read_text()) == protocol
    for i, text in enumerate(inputs):
        p = folder / f"{i:02}.json"
        if p.exists():
            continue
        try:
            q = attempt(text, protocol["seed"] + i * 101, protocol["model"])
        except Exception as e:
            q = dict(error=type(e).__name__, detail=str(e)[:150])
        write(p, q)
        print(i + 1, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
