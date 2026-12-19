"""An independent second calculation for open drafts with recognisable constraints.

No answers, examples, retrieval or model calls. Outside these languages retain
the raw draft for manual interpretation. Never send these records to releases.
"""

import re
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from math import comb, lcm


def read(text):
    s = " ".join(text.lower().strip(" .?").split())
    s = re.sub(r"^(?:ask (?:for )?|what is (?:the value of )?|calculate |find )", "", s)
    s = re.sub("^the ", "", s)
    integer = r"([1-9][0-9]{0,8})"
    if m := re.fullmatch(
        r"log(?:arithm)? of " + integer + " (?:to |with )?(?:the )?base " + integer, s
    ):
        return ("log", int(m[2]), int(m[1]))
    if m := re.fullmatch(
        r"log(?:arithm)? (?:to )?base " + integer + " of " + integer, s
    ):
        return ("log", int(m[1]), int(m[2]))
    if m := re.fullmatch(
        r"population variance of (?:the )?(?:(four|five|six|seven|eight|[0-9]+) )?(?:values |numbers |data set )?([0-9, ]+(?:and )?[0-9]+)",
        s,
    ):
        vals = m[2].replace(", and ", ", ").replace(" and ", ", ").split(",")
        if not 2 <= len(vals) <= 20 or not all(
            re.fullmatch(r"[0-9]{1,6}", x.strip()) for x in vals
        ):
            return
        names = ["four", "five", "six", "seven", "eight"]
        if m[1] and (names.index(m[1]) + 4 if m[1] in names else int(m[1])) != len(
            vals
        ):
            return
        return ("population", *map(int, vals))
    if m := re.fullmatch(
        r"how many integers from "
        + integer
        + r" (?:through|to) "
        + integer
        + r"(?: inclusive)? are divisible by (at least|exactly) one of ([0-9]+(?:, [0-9]+){0,5},? (?:and|or) [0-9]+)",
        s,
    ):
        vals = list(map(int, re.findall("[0-9]+", m[4])))
        if len(set(vals)) != len(vals) or not min(vals) > 0 or max(vals) > 10**6:
            return
        return ("multiples", int(m[1]), int(m[2]), m[3], *vals)
    if m := re.fullmatch(
        r"from (\d{1,2}) (?:distinct )?([a-z]+) and (\d{1,2}) (?:distinct )?([a-z]+)(?:, all distinct)?, (?:form a committee of (\d{1,2}) people\. ask how many committees have|how many committees of (\d{1,2}) people can be formed with) at least (\d{1,2}) \2 and at least (\d{1,2}) \4",
        s,
    ):
        if m[2] == m[4] or not ("all distinct" in s or s.count("distinct ") == 2):
            return
        return (
            "groups",
            int(m[1]),
            m[2],
            int(m[3]),
            m[4],
            int(m[5] or m[6]),
            int(m[7]),
            int(m[8]),
        )
    if m := re.fullmatch(
        r"how many (?:distinct )?(?:shortest )?paths from \(0, ?0\) to \((\d{1,2}), ?(\d{1,2})\) avoid \((\d{1,2}), ?(\d{1,2})\) (?:using|with) only unit steps (?:right or up|up or right)",
        s,
    ):
        return ("paths", *map(int, m.groups()))


def solve(facts):
    tag, *v = facts
    if tag == "log":
        base, n = v
        if base < 2:
            raise ValueError("A logarithm needs a valid base.")
        power, t = 0, n
        while t > 1:
            t, r = divmod(t, base)
            if r:
                raise ValueError("The logarithm is not a whole number.")
            power += 1
        return (
            power,
            base**power == n,
            "Easy",
            [
                f"The required exponent tells us how many factors of {base} make {n}.",
                f"It takes {power} exact divisions by {base} to reach 1.",
                f"Check in the original direction. {base}^{power} = {n}.",
            ],
        )
    if tag == "population":
        mean = F(sum(v), len(v))
        terms = [(x - mean) ** 2 for x in v]
        variance = sum(terms) / len(v)
        witness = F(sum((a - b) ** 2 for a, b in combinations(v, 2)), len(v) ** 2)
        return (
            variance,
            witness == variance,
            "Medium",
            [
                f"The population mean is {sum(v)} ÷ {len(v)} = {mean}.",
                "Square the distance of each observation from that mean. The squares are "
                + ", ".join(map(str, terms))
                + ".",
                f"Divide their sum by the full population size. {sum(terms)} ÷ {len(v)} = {variance}.",
            ],
        )
    if tag == "multiples":
        lo, hi, mode, *divisors = v
        if not lo <= hi or hi - lo > 50000:
            raise ValueError("Check the interval or narrow the search range.")
        counts = Counter(sum(n % d == 0 for d in divisors) for n in range(lo, hi + 1))
        total = counts[1] if mode == "exactly" else hi - lo + 1 - counts[0]
        # Independent inclusion-exclusion. Weight j-fold intersections by j
        # when only elements in a single set may contribute.
        tally = 0
        for j in range(1, len(divisors) + 1):
            for group in combinations(divisors, j):
                multiple = lcm(*group)
                tally += (
                    (-1) ** (j + 1)
                    * (j if mode == "exactly" else 1)
                    * (hi // multiple - (lo - 1) // multiple)
                )
        return (
            total,
            tally == total,
            "Hard",
            [
                f"Test every integer from {lo} through {hi} against "
                + ", ".join(map(str, divisors))
                + ".",
                f"Of {hi - lo + 1} integers, {counts[0]} have no matching divisor, {counts[1]} have one and {hi - lo + 1 - counts[0] - counts[1]} have several.",
                f"Count those with {mode} one matching divisor. The result is {total}.",
            ],
        )
    if tag == "groups":
        a, name, b, other, k, p, q = v
        if max(a, b, k) > 35 or not min(a, b, k) > 0:
            raise ValueError("Check the group sizes or reduce the population.")
        ways = [
            (j, k - j, comb(a, j), comb(b, k - j))
            for j in range(max(p, k - b), min(a, k - q) + 1)
        ]
        total = sum(x * y for _, _, x, y in ways)
        # Count subsets directly, tracking committee size and first-group count.
        dp = Counter({(0, 0): 1})
        for z in range(a + b):
            dp.update(
                {
                    (size + 1, m + int(z < a)): count
                    for (size, m), count in dp.items()
                    if size < k
                }
            )
        independent = sum(
            amount
            for (size, m), amount in dp.items()
            if size == k and m >= p and k - m >= q
        )
        return (
            total,
            total == independent,
            "Hard",
            [
                f"Split the {k} seats by group. Require at least {p} {name} and {q} {other}. Within each group order does not matter.",
                *[
                    f"Choose {i} of {a} {name} and {j} of {b} {other}. This gives {x} × {y} = {x * y} committees."
                    for i, j, x, y in ways
                ],
                f"The cases cannot overlap. Their sum is {total}.",
            ],
        )
    if tag == "paths":
        x, y, u, w = v
        if u > x or w > y or x + y > 32:
            raise ValueError("Check the blocked point and grid size.")
        all_paths = comb(x + y, x)
        blocked = comb(u + w, u) * comb(x + y - u - w, x - u)
        grid = {}
        for i in range(x + 1):
            for j in range(y + 1):
                grid[i, j] = (
                    0
                    if (i, j) == (u, w)
                    else 1
                    if i == j == 0
                    else grid.get((i - 1, j), 0) + grid.get((i, j - 1), 0)
                )
        return (
            all_paths - blocked,
            grid[x, y] == all_paths - blocked,
            "Hard",
            [
                f"Choose {x} positions for right steps among {x + y} moves. There are {all_paths} paths.",
                f"Through the forbidden point, choose the two legs separately. {comb(u + w, u)} × {comb(x + y - u - w, x - u)} = {blocked}.",
                f"Remove those paths once. {all_paths} − {blocked} = {all_paths - blocked}.",
            ],
        )
    raise ValueError("Unknown relation.")


def inspect(brief, draft, *, extended=True):
    result = dict(draft, flags=list(draft["flags"]), review_required=True)
    flags = result["flags"]
    result["evidence"] = "Model calculations only. Independently solve before use."
    parsed = read(brief)
    written = read(draft["stem"])
    if extended and not parsed and not written:
        from .count_check import read_counts

        parsed, written = read_counts(brief), read_counts(draft["stem"])
    if not parsed and not written:

        def digits(t):
            return Counter(
                re.findall(
                    r"(?<!\w)-?\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)
                )
            )

        if digits(brief) != digits(draft["stem"]):
            flags.append(
                "The draft changes numerical information. Compare the original conditions."
            )
        for qualifier in (
            "at least",
            "at most",
            "exactly",
            "strictly",
            "without replacement",
            "distinct",
            "nonnegative",
        ):
            if qualifier in brief.lower() and qualifier not in draft["stem"].lower():
                flags.append("Confirm the missing restriction “" + qualifier + "”.")
        return result
    if parsed != written:
        flags.append(
            "Cannot establish the same conditions in the brief and printed question."
        )
        return result
    try:
        from .count_check import count

        solver = count if written[0] in {"digit", "moves", "cube"} else solve
        value, ok, level, steps = solver(written)
        if not ok or int(value) != value or not 0 <= value <= 10**9:
            raise ValueError("No supported exact integer proof.")
    except ValueError as exc:
        flags.append(str(exc))
        return result
    answer = int(value)
    options = list(draft["options"])
    key = draft["key"]
    if answer not in options:
        options[key] = answer
    if len(set(options)) != 4 or options.count(answer) != 1:
        flags.append("Cannot establish four distinct choices.")
        return result
    if answer != draft["answer"] or answer != draft["reader"]["answer"]:
        flags.append(
            "Model disagreement with the independent calculation. Review the corrected solution."
        )
    result.update(
        original={
            k: draft[k]
            for k in ("answer", "key", "options", "steps", "calculation", "level")
        },
        evidence="Two calculations checked the same conditions in the brief and student question.",
        verification=written[0],
        steps=steps,
        options=options,
        key=options.index(answer),
        level=level,
        reason=steps[0],
        calculation=steps[-1],
        answer=answer,
    )
    return result


def attempt(brief, seed, model):
    from .checked_open import attempt as generate

    return inspect(brief, generate(brief, seed, model))
