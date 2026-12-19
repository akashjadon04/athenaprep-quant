"""Checks of these particular assessment briefs, independent of model responses.
These are deliberately case-specific witnesses, not an arbitrary text solver.
"""

from math import factorial, prod
from itertools import combinations, permutations, product
from statistics import median
from fractions import Fraction


def count_paths(x=0, y=0):
    if (x, y) in {(2, 1), (3, 3)} or x > 5 or y > 4:
        return 0
    if (x, y) == (5, 4):
        return 1
    return count_paths(x + 1, y) + count_paths(x, y + 1)


def answers():
    return [
        11 * 180 - 360,
        median([23, 15, 19, 28, 17, 16, 32]),
        85 + sum([12] * 15),
        2 * 13**2,
        list(range(5, 100, 4))[17],
        max(n for n in range(1, 85) if 84 % n == 126 % n == 0),
        next(n for n in range(10) if 3**n == 729),
        abs(2 - 11) + abs(3 - 15),
        next(n for n in range(46) if 49 - n + 45 - n + n + 11 == 87),
        next(n for n in range(721) if Fraction(n, 720) + Fraction(n, 1080) == 1),
        sum(t * t for t in range(14) if t**2 - 13 * t + 30 == 0),
        4 * (2**5 - 1),
        sum(360 % n == 0 for n in range(1, 361)),
        abs(1 * (2 - 11) + 9 * (11 - 2) + 5 * (2 - 2)) // 2,
        sum(a + b == 8 for a, b in product(range(1, 7), repeat=2)),
        (32 * 9 - 20 + 35 + 47) // 10,
        sum(
            all(p[j] < 5 or p[j + 1] < 5 for j in range(7))
            for p in permutations(range(8))
        ),
        sum(sum(t) == 14 for t in product(range(7), repeat=3)),
        max(x * y for x, y in product(range(1, 21), repeat=2) if 3 * x + 2 * y == 40),
        next(k for k in range(1, 316) if (k % 5, k % 7, k % 9) == (2, 3, 4)),
        sum(abs(k - 2) + abs(k + 5) <= 13 and k % 3 == 0 for k in range(-20, 21)),
        next(
            53 + 46 + 41 - 2 * (22 + 18 + 17) + 3 * t
            for t in range(18)
            if 140 - 57 + t == 100 - 8
        ),
        count_paths(),
        next(
            n
            for n in range(1, 150)
            if str(factorial(n)).endswith("0" * 24)
            and not str(factorial(n)).endswith("0" * 25)
        ),
        sum([7**2] * 6),
        min(4, 12 - 4) * 360 // 12,
        next(x for x in range(100) if 7 * x - 9 == 68),
        Fraction(22, 7) * 2 * 14,
        pow(7, 2026, 10),
        next(n for n in range(300) if 9 * n == 25 * 63),
        recurrence(),
        int("243", 5),
        next(
            n
            for n in range(100)
            if 25 + sum(4 if k <= 30 else 7 if k <= 50 else 11 for k in range(1, n + 1))
            == 428
        ),
        next(
            n
            for n in range(10, 100)
            if n - int(str(n)[::-1]) == 36 and prod(map(int, str(n))) == 21
        ),
        sum(2 in g and not (0 in g and 1 in g) for g in combinations(range(10), 4)),
        sum((5 - h) * (6 - w) for h in range(1, 5) for w in range(1, 6) if h != w),
    ]


def recurrence():
    a, b = 2, 5
    for _ in range(4):
        a, b = b, 2 * b - a + 1
    return b
