"""Independent numerical audit for the eight Hard routes. No application imports.

Input is only the rendered stem. This is an offline cross-check on a fixed
grammar, not a verifier of arbitrary English or of human difficulty.
"""

from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path
import re
import sys


def solve(text):
    numbers = list(map(F, re.findall(r"\b\d+(?:\.\d+)?", text)))
    if "two legs of equal distance" in text:
        fast, slow, halt, avg = numbers
        # Allocate the stop over one km of *each* leg.
        leg = halt / (120 / avg - 60 / slow - 60 / fast)
        if "total distance" in text:
            return 2 * leg
        if "slower leg" in text:
            return abs(60 * leg / slow - 60 * leg / fast)
    if "minutes late" in text and "minutes early" in text:
        slow, late, fast, early = numbers
        scheduled = (late * slow + early * fast) / (fast - slow)
        if "scheduled arrival" in text:
            return scheduled
        if "length of the route" in text:
            return (scheduled - early) * fast / 60
    if "weaker batch contribute" in text:
        lo, hi, mass, target = numbers
        # Excess sugar if all the blend came from the stronger source.
        excess = mass * (hi - target) / 100
        return excess * lo / (hi - lo)
    if "lost in the withdrawn sample" in text:
        tank, removed, final = numbers
        remaining = final * tank / 100
        return remaining * removed / (tank - removed)
    if "commission" in text and "required profit" in text:
        cost, discount, fee, profit = numbers
        paid = cost * (100 + profit) / (100 - fee)
        reduction = paid * discount / (100 - discount)
        if "taken off" in text:
            return reduction
        if "What marked price" in text:
            return paid + reduction
    raise ValueError("Unsupported target")


def audit(report):
    rows = report["rows"]
    assert (
        len(rows)
        == len({r["id"] for r in rows})
        == len({r["stem"] for r in rows})
        == 48
    )
    assert {r["slot_id"] for r in rows} == {
        s["id"] for s in report["slots"] if s["status"] == "done"
    }
    assert Counter(r["topic"] for r in rows) == dict(
        Motion=16, Mixtures=16, Percentages=16
    )
    assert Counter(r["level"] for r in rows) == {"Hard": 48}
    assert len({(r["rule"], r["variant"]) for r in rows}) == 8
    for r in rows:
        value = solve(r["stem"])
        choices = list(map(F, r["options"]))
        assert len(set(choices)) == len(choices) == 4
        assert choices.count(value) == 1 and choices.index(value) == r["key"], r["id"]
        assert list(map(F, r["witnesses"])) == [value]
        assert r["verified"] == (r["status"] == "review" and not r["flags"])
        assert all(t > 0 for t in r["tokens"])
    print(
        f"{len(rows)} independent Hard key checks passed. {sum(r['verified'] for r in rows)} routed to review."
    )


if __name__ == "__main__":
    audit(
        json.loads(
            Path(
                sys.argv[1] if len(sys.argv) > 1 else "data/hard/report.json"
            ).read_text()
        )
    )
