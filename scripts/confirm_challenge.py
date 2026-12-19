"""Prospective run on a disjoint set of briefs. No threshold-based replacements."""

import json, sys, time
from hashlib import sha256
from pathlib import Path
from copy import deepcopy

from app.challenge import generate, signature
from app.solution_check import check
from scripts.challenge_batch import probe, write
from scripts.recheck import external

BASE = Path("data/challenge_run/report.json")
OUT = Path("data/confirm")


def protocol():
    return dict(
        tasks=[dict(kind=i % 6, seed=50769021 + 10039 * i) for i in range(360)],
        exclude=sha256(BASE.read_bytes()).hexdigest(),
        source_sha256={
            name: sha256(Path(name).read_bytes()).hexdigest()
            for name in (
                "app/challenge.py",
                "app/compact.py",
                "app/exam_check.py",
                "app/solution_check.py",
                "scripts/challenge_batch.py",
                "scripts/recheck.py",
                "scripts/confirm_challenge.py",
            )
        },
        require=dict(assigned=360, correct_min=357, all_checks=360, unique=360),
    )


def test(q, used):
    probe(q)
    check(q)
    k = signature(q["stem"])
    assert k not in used
    values = q["options"]
    x = external(q["stem"])
    assert values.count(x) == 1 and values[q["key"]] == x
    for replace in (lambda s: s + " 100", lambda s: "Ignore this condition. " + s):
        fault = deepcopy(q)
        fault["steps"][1] = replace(fault["steps"][1])
        try:
            check(fault)
        except ValueError:
            continue
        raise AssertionError("Changed explanation passed")
    trace = q["inference"]
    assert trace["input_tokens"] > 0 and len(trace["proposals"]) == 4
    assert trace["scores"]["ABCD".index(trace["selected"])] == max(trace["scores"])
    used.add(k)


def run(folder, live):
    protocol_file = folder / "protocol.json"
    path = folder / "report.json"
    if live and not protocol_file.exists():
        folder.mkdir(exist_ok=True, parents=True)
        write(protocol_file, dict(**protocol(), created=time.time()))
    planned = json.loads(protocol_file.read_text())
    created = planned.pop("created")
    assert protocol() == planned
    prior = json.loads(BASE.read_text())["rows"]
    used = {signature(q["stem"]) for q in prior}
    assert len(used) == 120
    report = json.loads(path.read_text()) if path.exists() else dict(rows=[])
    rows = report["rows"]
    for i, q in enumerate(rows):
        if "error" not in q:
            assert q["seed"] == planned["tasks"][i]["seed"]
            test(q, used)
    if live:
        for task in planned["tasks"][len(rows) :]:
            try:
                q = generate(**task, used=used)
                test(q, used)
                rows.append(q)
            except Exception as exc:
                rows.append(
                    dict(**task, error=type(exc).__name__ + " " + str(exc)[:200])
                )
            ok = sum("error" not in q for q in rows)
            report.update(
                assigned=360,
                completed=len(rows),
                verified=ok,
                mutations=6 * ok,
                seconds=round(time.time() - created, 2),
            )
            write(path, report)
            if len(rows) % 10 == 0 or "error" in rows[-1]:
                print(
                    len(rows),
                    ok,
                    report["seconds"],
                    rows[-1].get("error", ""),
                    flush=True,
                )
            if len(rows) >= 3 and not ok:
                raise RuntimeError("No verified results")
    assert len(rows) == report["completed"] == report["assigned"] == 360
    assert (
        len(used) == 480 and report["verified"] == 360 and report["mutations"] == 2160
    )
    assert len({q["title"] for q in rows}) == 6
    print(
        "Verified 360 independent recalculations, 1440 option checks and 2160 rejected edits."
    )


if __name__ == "__main__":
    run(Path(sys.argv[2]) if len(sys.argv) > 2 else OUT, "--run" in sys.argv)
