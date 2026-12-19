"""Offline references. Neither the web author nor the run script imports this module."""

import json
import math
import statistics
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path

from scripts.holdout import save, sha


def load(p):
    return json.loads(Path(p).read_text())


def only(values):
    found = list(values)
    assert len(found) == 1
    return found[0]


def support(n):
    factors = set()
    for i in range(2, n + 1):
        while n % i == 0:
            n //= i
            factors.add(i)
    return factors


def references():
    # Deliberately separate methods: exhaustive enumerations, direct geometry,
    # equivalent identities and exact fractions, no model or expression interpreter.
    pairs = list(product(range(1, 21), repeat=2))
    dice = list(product(range(1, 7), repeat=3))
    u = list(range(1, 121))
    return {
        "frontier": [
            23 * 14,
            2 * 6 * 12 // (6 + 12),
            (13 << 9),
            abs(-17 - 5),
            sum([24] * 18) - 35,
            F(250 * 32, 1000),
            4 * 7 * 9 - 2 * 6 * 9,
            sum(k % 8 != 0 for k in range(1, 48 * 35 + 1)),
            sum(math.gcd(i, 36) == 4 for i in range(26, 81)),
            max(i for i in range(0, 16, 3) if 7 * 15 + 4 * i <= 145),
            sum(
                a + b + c == 20 and a + b > c
                for a, b, c in combinations(range(1, 20), 3)
            ),
            sum(
                (b - a) % 2 == 1 and b - a >= 5
                for a, b in combinations(range(1, 17), 2)
            ),
        ],
        "holdback": [
            8 * 27,
            13 - (-4),
            10000 + 1000 + 1100,
            100 * 7 // 20,
            24 * 18 - 57,
            (12000 - 1800) // 300,
            9 + 12 + math.isqrt(9**2 + 12**2),
            5 + (234 - 18 * 5) // 12,
            sum(a * b % 6 == 0 for a, b in combinations(range(1, 10), 2)),
            sum(5 * x + 60 <= 150 and 5 * x + 60 < 9 * x + 20 for x in range(1, 31)),
            sum((n * n) % 8 == 1 for n in range(5, 151, 5)),
            max(a * (30 - a) for a in range(2, 30, 2) if 30 - a >= a + 4),
        ],
        "blind": [
            (25 - 7) // (8 - 2),
            9 * 7 - 12,
            statistics.mode([6, 8, 7, 8, 9, 6, 8]),
            22 * 7 * 4,
            sum(math.comb(9, i) for i in range(10)),
            min(n for n in range(174) if 8 * n >= 173),
            432 // 48,
            F(30 * 4 + 5 * 6, 10),
            22 * 7,
            18 // 2,
            (80 * 15 + 320) // 80,
            900 // 30,
            statistics.mean([30] * 12 + [45] * 8),
            20 * only(i for i in range(26) if i * i + 400 == 625),
            240 * 90 // 15,
            27**2 - 4**2,
            len(({*range(4, 201, 4)} | {*range(6, 201, 6)}) - {*range(9, 201, 9)}),
            min(
                i + j for i, j in product(range(18), range(10)) if 6 * i + 11 * j == 100
            ),
            sum(i < -4 or i > 3 for i in range(-19, 20, 2)),
            max(x * y for x in range(1, 55) for y in range(1, 55) if x + 2 * y == 54),
            sum(sum(d) == 10 and len(set(d)) == 3 for d in dice),
            sum(
                a == d and len({a, b, c}) == 3
                for a, b, c, d in product(range(1, 6), repeat=4)
            ),
            sum(170 <= 7 * 20 + 4 * a <= 200 for a in range(15)),
            sum(
                len(support(n)) == 2 and support(n) <= {2, 3, 5} for n in range(1, 101)
            ),
        ],
        "prospective": [
            180 - 68,
            8 * 7 * 6,
            len(list(product("abcd", repeat=5))),
            18 * 25,
            math.isqrt(36 + 64),
            14 * 7,
            sum(sum(p) == 2 for p in product([0, 1], repeat=4)),
            89 - 17,
            15 * 100 // 60,
            18 * 18,
            only(i for i in range(31) if 4 * i - (30 - i) == 85),
            (28 * 35 - 84) // 8,
            F(math.comb(5, 2), math.comb(10, 2)).numerator,
            8 * 8 - 4,
            only(i for i in range(101) if 80 * 3 + i * 2 == 86 * 5),
            6 * (80 + 45),
            sum(str(i) == str(i)[::-1] for i in range(105, 1000, 7)),
            max(
                11 * i + 5 * j
                for i, j in pairs
                if min(i, j) >= 2 and 7 * i + 4 * j <= 50
            ),
            sum(x < y and math.gcd(x, y) == 1 and x + y == 18 for x, y in pairs),
            min(max(2 * x + 7, 19 - 3 * x) for x in range(-12, 13)),
            len({sum(v) for v in product((4, 6, 9), repeat=4) if sum(v) < 35}),
            sum(
                y - x >= 3 and (x + y) % 2 == 0 for x, y in combinations(range(1, 8), 2)
            ),
            len(({n * n for n in u} ^ {n**3 for n in u}) & set(u)),
            min(2 * (a + b) for a, b in pairs if a * b == 180 and b < a <= 2 * b),
        ],
        "extended": [
            360 // 15,
            43 - 1,
            32 + 7 * 9,
            F(2 * 22 * 14, 7 * 4),
            3 - (11 - 3),
            12 - 1,
            3 * 7 + 5 * 2,
            2 * 27 - 3 + 4,
            (890 - 50) // 4,
            4500 // 150,
            8 * (12 // 2),
            12 * only(x for x in range(1, 20) if x**3 == 729),
            math.isqrt(26**2 - 10**2) - 6,
            60 * 40 // 80,
            180 // 15 + 270 // 15,
            F(12, 30 - 8).denominator,
            sum(i % sum(map(int, str(i))) == 0 for i in range(10, 100)),
            sum(i * j < 40 and i + j > 11 and max(i, j) <= 12 for i, j in pairs),
            sum(sum(c) == 15 for c in combinations(range(1, 10), 3)),
            len([g for g in combinations("RRRRBBBGG", 4) if len(set(g)) == 3]),
            25 + (25 - 1) // 2,
            sum(i * i + j * j < 25 for i, j in pairs),
            sum(
                5 in g and min(g[1] - g[0], g[2] - g[1]) > 1
                for g in combinations(range(1, 10), 3)
            ),
            sum(
                w + d + l == 12 and w > d and 2 * w + d == 16
                for w, d, l in product(range(13), repeat=3)
            ),
        ],
    }


def calculate(name):
    base = Path("data") / name
    texts, levels, manifest, issues = (
        load(base / (x + ".json")) for x in ["briefs", "levels", "manifest", "findings"]
    )
    expected = references()[name]
    assert len(expected) == len(texts) == len(levels) == len(manifest["tasks"])
    assert manifest["inputs"] == sha(base / "briefs.json") and manifest[
        "rubric"
    ] == sha(base / "levels.json")
    for p, value in manifest["hashes"].items():
        saved = base / "archive" / Path(p).name
        assert sha(saved if saved.exists() else p) == value, p
    rows = []
    matrix = [[0] * 4 for _ in range(3)]
    names = ["Easy", "Medium", "Hard"]
    counts = {
        "correct": 0,
        "agreement": 0,
        "usable": 0,
        "produced": 0,
        "extra_calls": 0,
        "calls": 0,
        "without_repair": 0,
    }
    for i, ((topic, level, why), brief, answer) in enumerate(
        zip(levels, texts, expected)
    ):
        assert int(answer) == answer
        d = load(base / f"{i:02}.json")
        trace = d.pop("trace")
        row = {
            "id": i,
            "type": topic,
            "brief": brief,
            "answer": int(answer),
            "note": why,
            "level": level,
            "valid": False,
            "issue": "",
            "calls": len(trace),
        }
        rows.append(row)
        counts["calls"] += len(trace)
        counts["extra_calls"] += sum(
            max(0, sum(t["role"] == role for t in trace) - 1)
            for role in ["reader", "writer"]
        )
        stem = None
        for t in trace:
            assert sha256(t["prompt"].encode()).hexdigest() == t["prompt_hash"]
            is_writer = t["role"] == "writer"
            supplied = brief if is_writer else stem
            assert supplied and t["prompt"].endswith(
                "\n" + json.dumps(supplied, ensure_ascii=False)
            )
            if is_writer:
                try:
                    stem = json.loads(t["response"])["a_question"].strip()
                except (KeyError, ValueError):
                    pass
        if "error" in d:
            row["issue"] = (
                "No draft passed the calculator or schema checks. " + d["message"]
            )
            matrix[names.index(level)][3] += 1
            continue
        assert d["stem"] == stem and d["model"] == manifest["model"]
        assert (
            len(d["options"]) == len(set(d["options"])) == 4
            and d["answer"] == d["options"][d["key"]]
        )
        counts["produced"] += 1
        counts["correct"] += d["answer"] == answer
        counts["agreement"] += d["level"] == level
        matrix[names.index(level)][names.index(d["level"])] += 1
        errors = []
        if d["answer"] != answer:
            errors.append("Wrong key.")
        if d["reader"]["answer"] != answer:
            errors.append("Reader missed the result.")
        if d["flags"]:
            errors.append("Held by the automatic checks.")
        if str(i) in issues:
            errors.append(issues[str(i)])
        row.update(result=d, issue=" ".join(errors), valid=not errors)
        counts["usable"] += not errors
        counts["without_repair"] += not errors and len(trace) == 2
    f1 = [
        (2 * matrix[i][i]) / (sum(matrix[i]) + sum(r[i] for r in matrix))
        for i in range(3)
    ]
    return dict(
        name={
            "blind": "Pilot · no key",
            "prospective": "Second run · no key",
            "extended": "Third run · no key",
            "holdback": "Fourth run · no key",
            "frontier": "Latest 12 · no key",
        }[name],
        matrix=matrix,
        n=len(rows),
        **counts,
        macro_f1=round(sum(f1) / 3, 3),
        rows=rows,
        criteria=manifest["criteria"],
    )


if __name__ == "__main__":
    import sys

    for name in sys.argv[1:] or [
        "blind",
        "prospective",
        "extended",
        "holdback",
        "frontier",
    ]:
        stats = calculate(name)
        print({k: v for k, v in stats.items() if k not in ("criteria", "rows")})
        save(Path("data") / name / "report.json", stats)
