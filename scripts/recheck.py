"""Recompute the two new score sheets without a model, key input or grading API."""

from collections import Counter
from fractions import Fraction as F
import hashlib
import json
import re
from pathlib import Path
from scripts.hard_audit import solve

ROOT = Path("data")


def read(path):
    return json.loads((ROOT / path).read_text())


def external(stem):
    """Read only numerical facts from the six original paper-inspired forms."""
    values = list(map(int, re.findall(r"[0-9]+", stem)))
    if "rider A" in stem:
        lead, a, b, behind, delay = values
        # Run the two trajectories on a clock, without using either solution equation.
        meetings = [t for t in range(delay + 1, 1000) if a * t + lead == b * t]
        assert len(meetings) == 1
        t = meetings[0]
        return F(behind + b * t, t - delay)
    if "coach timetable" in stem:
        start, section, v, speed, pause, difference = values
        # Enumerate possible integral timetable minutes. Printed inputs ensure
        # exact whole minutes, and the travel-time difference is monotone.
        lengths = []
        for t in range(1, 1001):
            d = F(t * (100 - start) * v, 60 * (100 - section))
            if 60 * d / speed + pause == t + difference:
                lengths.append(d)
        assert len(lengths) == 1
        return lengths[0]
    if "syrup" in stem:
        water, loss, pure, target = values
        roots = []
        for original in range(water + 1, 1000):
            syrup = F(original + water, 2)
            after = syrup * (100 - loss) / 100
            if (after + pure) * 100 == (2 * after + pure) * target:
                roots.append(original)
        assert len(roots) == 1
        return roots[0]
    if "dye" in stem:
        tank, percent, draw, threshold = values
        dye = F(percent * tank, 100)
        for cycle in range(1, 101):
            dye -= dye * draw / tank
            if dye * 100 < tank * threshold:
                return cycle * draw
        raise ValueError("No crossing")
    if "wages" in stem:
        ab, bc, ac, x, y, z = values
        gap = ac - bc
        b = F(ab - gap, 2)
        a, c = ab - b, bc - b
        assert a + c == ac
        return (a * x + b * y + c * z) / 100
    if "repurchase" in stem or "buys it back" in stem:
        cost, gain, discount, fee, target = values
        initial_cash = F(cost * gain, 100)
        acquisition = (cost + initial_cash) * (100 - discount) / 100
        required = F(cost * target, 100) - initial_cash
        return (acquisition + required) * 100 / (100 - fee)
    raise ValueError("Cannot identify this challenge")


def assess_papers():
    protocol = read("challenge_run/protocol.json")
    for f, d in protocol["source_sha256"].items():
        assert hashlib.sha256(Path(f).read_bytes()).hexdigest() == d, f
    report = read("challenge_run/report.json")
    tasks = protocol["tasks"]
    rows = report["rows"]
    assert len(tasks) == report["assigned"] == 120
    assert len(rows) == report["completed"] == len(tasks)
    signatures = set()
    counts = Counter()
    keys = Counter()
    for task, q in zip(tasks, rows, strict=True):
        assert "error" not in q, q
        assert task["seed"] == q["seed"]
        counts[q["title"]] += 1
        answer = external(q["stem"])
        values = q["options"]
        assert len(set(values)) == len(values) == 4 and values.count(answer) == 1
        assert values.index(answer) == q["key"]
        assert q["proof"]["fits"] == [x == answer for x in values]
        assert len(q["steps"]) == 4 and all(len(s) > 15 for s in q["steps"])
        assert q["inference"]["input_tokens"] > 0
        scores = q["inference"]["scores"]
        assert scores["ABCD".index(q["inference"]["selected"])] == max(scores)
        signature = tuple(re.findall(r"[0-9]+", q["stem"]))
        assert signature not in signatures
        signatures.add(signature)
        keys["ABCD"[q["key"]]] += 1
    assert len(counts) == 6 and set(counts.values()) == {20}
    return dict(
        checked=len(rows),
        distinct=len(signatures),
        methods=counts,
        key_positions=keys,
        seconds=report["seconds"],
        mutations=report["mutations"],
    )


def assess_queue():
    report = read("qualification/report.json")
    rows = report["rows"]
    assert report["completed"] == report["assigned"] == len(rows) == 120
    assert report["peak"] == 2 and not report["errors"]
    assert set(r["slot"] for r in rows) == set(range(1, 121))
    base = [
        q
        for name in ("first", "report")
        for q in read("hard/" + name + ".json")["rows"]
    ]
    identity = lambda q: (q["topic"], tuple(re.findall(r"[0-9]+", q["stem"])))
    seen = {identity(q) for q in base}
    stats = Counter()
    topics = Counter()
    flags = Counter()
    for row in rows:
        attempts = row["attempts"]
        assert 1 <= len(attempts) <= 3
        for i, q in enumerate(attempts):
            assert all(t > 0 for t in q["tokens"])
            assert q["difficulty"] == "Hard"
            assert len(q["steps"]) >= 4 and q["reason"]
            choices = list(map(F, q["choices"]))
            answer = solve(q["stem"])
            assert len(set(choices)) == len(choices) == 4
            assert (
                choices.count(answer) == 1
                and choices[q["proposed"]] == answer == F(q["expected"])
                and q["correct"]
            )
            stats["drafts"] += 1
            flags.update(q["flags"])
            if i < len(attempts) - 1:
                assert q["flags"] and set(q["flags"]) <= {
                    "Similar wording",
                    "Duplicate",
                }
            elif q["flags"]:
                assert row["status"] == "held"
            else:
                assert row["status"] == "review" and identity(q) not in seen
        q = attempts[-1]
        seen.add(identity(q))
        topics[q["topic"]] += 1
        stats["keys"] += int(q["correct"])
        stats["first_clear"] += int(not attempts[0]["flags"])
        stats["clear"] += int(row["status"] == "review")
        stats["wrong_clear"] += int(row["status"] == "review" and not q["correct"])
    assert topics == dict(Motion=40, Mixtures=40, Percentages=40)
    assert report["correct"] == stats["keys"]
    for k in ("drafts", "first_clear", "clear"):
        assert stats[k] == report[k]
    return dict(
        **stats,
        seconds=report["seconds"],
        flags=flags,
        topics=topics,
        held=120 - stats["clear"],
    )


if __name__ == "__main__":
    summary = dict(challenges=assess_papers(), queue=assess_queue())
    text = json.dumps(summary, indent=2)
    (ROOT / "qualification/summary.json").write_text(text + "\n")
    print(text)
