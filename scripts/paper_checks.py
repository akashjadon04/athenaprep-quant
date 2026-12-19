"""Exact cross-checks on adapted conditions. For grading only, never prompt inputs."""

from fractions import Fraction as F
from itertools import count
from pathlib import Path
import json


def solutions():
    # Use balance equations, enumeration and independent inverse calculations.
    cost = next(c for c in range(4860, 10000) if 81 * c == 486000)
    middle = (30 * 40000 + 30 * 60000 - 20 * 50000) // 2
    ends = 30 * 40000 - middle, 30 * 60000 - middle
    assert sum(ends) == 20 * 50000
    r = F(6 * 8, 6 + 8 + 10)
    second = F(22000) * F(102, 100) ** 12 / (F(102, 100) ** 10 * F(11, 10))
    duration = next(
        t for t in range(1, 1440) if F(t + 210, 3) == F(2 * t, 3) * F(40, 60)
    )
    volumes = [
        (w, w + 2) for w in range(1, 100) if F(w + 2 + 15, w * 2 + 4 + 15) == F(4, 5)
    ]
    assert len(volumes) == 1
    w, a = volumes[0]
    relative_pay = F(1, 20) / F(5, 80)
    proceeds = 1200
    repurchase = F(4, 5) * proceeds
    resale = 500 + 1000 + repurchase - proceeds
    time = F(225, 1000 * 90)
    third = 40 + F(54, 1000) / time
    milk = F(40)
    for j in count(1):
        milk -= milk / 10
        if milk < 20:
            break
    return [
        F(cost * 117, 100) - 4860,
        F(2 * ends[0] + middle + 3 * ends[1], 40),
        r,
        second,
        duration,
        F(w * 100, a),
        relative_pay * 100,
        (resale - repurchase) * 10000 / repurchase,
        third * 10,
        j,
    ]


def verify():
    gold = [r[4] for r in json.loads(Path("data/papers/map.json").read_text())]
    assert solutions() == gold
    return gold


if __name__ == "__main__":
    print(verify())
