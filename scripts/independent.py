"""Offline answer book. No inference path imports this file."""

from fractions import Fraction as F
from itertools import combinations, product
from math import comb, isqrt
from pathlib import Path
import json


def expected():
    # Separate from both the author and runtime solver.
    return {
        "inspection": [
            80 + 17,
            44 * F(840, 112),
            F(114, 4),
            40,
            F(18, 60) / (F(1, 45) - F(1, 48)),
            6 * 38 - 9,
            (F(34, 60) / (F(1, 54) - F(1, 60))) * F(1, 4),
            F(40 * 78 * 90, 60 * 12),
            F(180 * 22, 100) + 5,
            196 // 7,
            140 - 84,
            F(40 * 14, 100),
            21,
            F(45 * 28, 100) * F(15, 30),
            35,
            F(35 * 12, 30),
            3850 - 616,
            340,
            1200 - 60,
            F(30 * 18, 100),
            (600 + 900) - 1440,
            2500,
            860,
            3000,
        ],
        "atlas": [
            comb(17, 2) - 17,
            sum(k * k for k in range(1, 16)),
            (13 + 27) // 2,
            comb(7, 3),
            28 * 9 // 12,
            isqrt(728),
            32,
            comb(9, 3),
            12 * 7 + 12 - 7,
            100 - 6 * 4,
            5367 % 43,
            (19 + 54) % 24,
            22,
            11 * 12 * 13,
            40 * 9,
            27 * 27,
            12000 + 5 * (84000 - 12000) // 8,
            22 * (21 + 14),
            39,
            sum(len(str(n)) for n in range(1, 87)),
            15000 * 2 // 5,
            (90 - 42) // 3,
            (240 // 12) ** 2 + 25,
            137 % 11,
            120 + 195 // 3,
            96 + 2 * 20 * 5,
            720 // 6,
            120 // 10,
            14,
            next(
                n
                for n in range(10, 100)
                if sum(map(int, str(n))) == 11 and n - int(str(n)[::-1]) == 27
            ),
            (25 * 32 - 5 * 40) // 20,
            (87 - 1) // 2,
            sum(2520 % i == 0 for i in range(2, 100, 5)),
            sum((7 - i) * (10 - i) for i in range(1, 7)),
            sum(
                2 * i + 5 * j + 10 * k == 86
                for i, j, k in product(range(10), range(9), range(8))
            ),
            sum(a * b >= 60 for a in range(1, 10) for b in range(a, 19 - a)),
            max(
                i * i for i in range(1, 39) if i * i % 10 == 9 and i * i // 100 % 2 == 0
            ),
            sum(3 * i + 5 * j == 210 for j, i in combinations(range(1, 46), 2)),
            sum(25 - d for d in range(4, 25, 4) if d % 6),
            sum(
                len(s) == 3 and s[0] != s[1] and s[1] != s[2]
                for s in map(str, range(102, 1000, 17))
            ),
            sum(2 <= 217 % n <= 5 for n in range(8, 26)),
            sum(i % 3 != 0 and i % 5 != 0 for i in range(11, 47)),
            14 * (14 - 1 - 2 * 3) // 2,
            max(i * j for i, j in combinations(range(1, 28), 2) if 2 * i + 3 * j <= 55),
            sum(i % 11 == i % 7 for i in range(3, 251, 3)),
            sum(80 // i for i in range(3, 20)),
            len(
                {F(i, j) for i, j in combinations(range(1, 19), 2) if 2 * i < j < 3 * i}
            ),
            sum(
                a + b + c == 24 and c - a <= 7
                for a, b, c in combinations(range(1, 16), 3)
            ),
        ],
    }


if __name__ == "__main__":
    for name, values in expected().items():
        p = Path("data") / name / "answers.json"
        with p.open("x") as out:
            json.dump(list(map(str, values)), out, indent=2)
        print(name, len(values), list(map(str, values)))
