"""Bounded numerical briefs for low-capacity skills on the live queue.

The original samplers stay immutable for the published experiments. For
the narrow domains below the scheduler supplies one vetted set of givens,
using the existing fixed-facts authoring path. No key is passed to a model.
"""

from functools import lru_cache
from itertools import product
from math import lcm
from random import Random


@lru_cache(maxsize=4)
def stock(method):
    if method == 17:
        # Select whole rupee list prices and fees, then reverse the profit.
        # C(100 + profit)*100 = marked(100 - discount)(100 - fee).
        candidates = []
        for discount, fee, profit in product(
            (10, 12, 15, 16, 20, 25, 30),
            (5, 8, 10, 12, 15, 20),
            (10, 12, 15, 20, 25, 30, 35, 40),
        ):
            for marked in range(1500, 16001, 250):
                paid = marked * (100 - discount) // 100
                net, cents = divmod(paid * (100 - fee), 100)
                cost, remainder = divmod(net * 100, 100 + profit)
                if not (cents or remainder or cost % 5) and cost >= 1000:
                    candidates.append((cost, discount, fee, profit))
        return tuple(candidates)
    if method == 10:
        return tuple(
            (m * m * k, m * k)
            for m in range(3, 13)
            for k in range(1, 31)
            if m * m * k <= 1500
        )
    if method == 16:
        return tuple(
            (price, gain, loss)
            for gain, loss in product((10, 12, 15, 20, 25, 30), repeat=2)
            if loss >= gain
            for price in (lcm(100 + gain, 100 - loss) * k for k in range(1, 61))
            if 1000 <= price <= 30000
        )
    if method == 2:
        return tuple(
            (a, b)
            for a in range(36, 121)
            for b in range(24, a - 7)
            if (a * 100) % (a + b) == 0 and (2 * a * b * 100) % (a + b) == 0
        )
    return ()


def assign(method, seed, used):
    pool = stock(method)
    if not pool:
        return None
    offset = Random(seed).randrange(len(pool))
    for j in range(len(pool)):
        values = pool[(offset + j) % len(pool)]
        if (method, values) not in used:
            return list(values)
    raise ValueError("No unused fact sets remain for this method")
