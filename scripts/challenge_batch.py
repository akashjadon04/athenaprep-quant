"""A separate model-assisted CAT skill transfer run with a fixed protocol."""

import time
import json
from hashlib import sha256
from pathlib import Path
from copy import deepcopy
import sys

from app.challenge import generate, signature
from app.exam_check import verify


def freeze(folder):
    folder.mkdir(exist_ok=True, parents=True)
    files = [
        "app/challenge.py",
        "app/compact.py",
        "app/exam_check.py",
        "scripts/challenge_batch.py",
    ]
    tasks = [dict(kind=j % 6, seed=31081349 + 8311 * j) for j in range(120)]
    protocol = dict(
        tasks=tasks,
        source_sha256={n: sha256(Path(n).read_bytes()).hexdigest() for n in files},
        created=time.time(),
    )
    if (folder / "protocol.json").exists():
        previous = json.loads((folder / "protocol.json").read_text())
        assert all(previous[k] == protocol[k] for k in ("tasks", "source_sha256"))
        return previous
    write(folder / "protocol.json", protocol)
    return protocol


def write(p, data):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(p)


def probe(q):
    checks = verify(q)
    assert sum(checks["fits"]) == 1
    assert len(q["steps"]) == 4
    assert q["proof"] == checks
    for fault in ("key", "statement", "options", "unit"):
        r = deepcopy(q)
        if fault == "key":
            r["key"] = (r["key"] + 1) % 4
        if fault == "options":
            r["options"][0] = r["options"][1]
        if fault == "statement":
            r["stem"] += " Assume a different rate."
        if fault == "unit":
            r["unit"] = "unknown"
        try:
            verify(r)
        except ValueError:
            continue
        raise AssertionError(f"Escaped {fault}")


def main(folder):
    protocol = freeze(folder)
    report = folder / "report.json"
    rows = []
    used = set()
    if report.is_file():
        rows = json.loads(report.read_text())["rows"]
        used = {signature(q["stem"]) for q in rows if "stem" in q}
    for task in protocol["tasks"][len(rows) :]:
        try:
            q = generate(**task, used=used)
            probe(q)
            key = signature(q["stem"])
            assert key not in used
            used.add(key)
            rows.append(q)
        except Exception as exc:
            rows.append(dict(**task, error=f"{type(exc).__name__}: {str(exc)[:100]}"))
        ok = sum("error" not in q for q in rows)
        write(
            report,
            dict(
                assigned=len(protocol["tasks"]),
                completed=len(rows),
                verified=ok,
                mutations=4 * ok,
                seconds=round(time.time() - protocol["created"], 1),
                rows=rows,
            ),
        )
        print(
            len(rows),
            ok,
            rows[-1].get("error", rows[-1].get("inference", {}).get("ms")),
            flush=True,
        )
        if len(rows) >= 3 and not ok:
            raise SystemExit("Model unavailable")
    assert len(used) == 120


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "data/challenge_run"))
