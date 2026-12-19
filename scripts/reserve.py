"""Pre-score an independent reference set before inference."""

from itertools import combinations, product
from fractions import Fraction as F
from math import comb, gcd
from pathlib import Path
import time
from scripts.holdout import save, sha

base = Path("data/reserve")


def answers():
    return [
        44,
        8 + comb(8, 2),
        125,
        29,
        204,
        39,
        8,
        1495,
        37,
        15,
        2 * comb(19, 2),
        102,
        24,
        104 + 140 - 210,
        40,
        2 / (F(1, 12) + F(1, 15) + F(1, 20)),
        62,
        1400,
        320,
        22,
        300,
        next(n for n in range(6, 200) if F(n - 3, n + 2) == F(3, 4)),
        10,
        20,
        sum(0 <= 16 - a - b <= 9 for a, b in product(range(8), range(7))),
        len(set().union(*(set(range(s, 121, s)) for s in (4, 9, 25)))),
        comb(5, 2) * comb(6, 3) + comb(5, 3) * comb(6, 2),
        sum(
            a + b <= 30 and 11 * a + 6 * b == 198
            for a, b in product(range(1, 31), repeat=2)
        ),
        sum(n % 3 != 0 for n in range(3, 181, 4)),
        sum(sum(t) == 15 for t in combinations(range(1, 10), 3)),
        max(s * (22 - 2 * s) * (16 - 2 * s) for s in range(1, 8)),
        sum(gcd(n, 90) == 1 for n in range(2, 90, 7)),
        sum(0 <= 4 * c - 60 <= 27 - c for c in range(28)),
        sum(sum(i % k == 0 for k in (6, 10, 15)) == 1 for i in range(1, 251)),
        sum(a * b * c == 360 for a, b, c in combinations(range(1, 31), 3)),
        min(24 * b + 15 * ((47 - 7 * b + 3) // 4) for b in range(6)),
    ]


if __name__ == "__main__":
    assert not (base / "lock.json").exists()
    spec = [s.split("|") for s in (base / "spec.txt").read_text().splitlines()]
    assert len(answers()) == len(spec) == 36
    save(
        base / "levels.json",
        [[s[0], ["Easy", "Medium", "Hard"][i // 12], s[1]] for i, s in enumerate(spec)],
    )
    save(base / "briefs.json", [s[2] for s in spec])
    save(base / "answers.json", list(map(str, answers())))
    save(
        base / "lock.json",
        dict(
            epoch=time.time(),
            hashes={
                name: sha(base / name)
                for name in ("answers.json", "levels.json", "briefs.json")
            },
            criteria="All 36, same paired checks as atlas. Require visible computation or enumeration and no contradictory reasoning. Report level agreement separately.",
        ),
    )
