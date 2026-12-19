"""Bounded natural-language counting checks. Match the whole statement twice."""

from math import comb
import re


def read_counts(text):
    text = " ".join(text.lower().strip(" .?").split())
    steps = re.fullmatch(
        r"a staircase has ([1-9]\d?) steps\. a climber takes either ([1-9]) or ([1-9]) steps per move and never takes two \3-step moves consecutively\. (?:ask for the number of possible sequences|how many possible sequences are there)",
        text,
    )
    if steps and steps[2] != steps[3]:
        return ("moves", *map(int, steps.groups()))
    digits = re.fullmatch(
        r"a list contains the integers from ([1-9]\d{0,4}) through ([1-9]\d{0,4})\. (?:ask how many times the digit (\d) is written|how many times is the digit (\d) written) when every number appears once in ordinary decimal notation",
        text,
    )
    if digits and int(digits[2]) >= int(digits[1]):
        return ("digit", int(digits[1]), int(digits[2]), int(digits[3] or digits[4]))
    edges = re.fullmatch(
        r"a cube (?:of side|with side length) ([1-9]\d{0,2}) cm (?:has all outside faces painted and is|is painted on all outside faces and then) cut into (?:smaller )?cubes (?:of side|with side length) ([1-9]\d?) cm\. (?:ask how many|how many of these) small cubes have exactly (\d) painted faces",
        text,
    )
    if edges:
        big, little, number = map(int, edges.groups())
        if big % little == 0 and 2 <= big // little <= 50 and number <= 3:
            return ("cube", big, little, number)


def count(facts):
    tag, a, b, c = facts
    if tag == "moves":
        # Classify by the number of restricted moves, then choose separate gaps.
        rows = []
        for j in range(a // c + 1):
            k, rem = divmod(a - j * c, b)
            if not rem and k + 1 >= j:
                rows.append((k, j, comb(k + 1, j)))
        total = sum(n for _, _, n in rows)
        free, limited = [1] + [0] * a, [0] * (a + 1)
        for pos in range(1, a + 1):
            if pos >= b:
                free[pos] = free[pos - b] + limited[pos - b]
            if pos >= c:
                limited[pos] = free[pos - c]
        return (
            total,
            total == free[a] + limited[a],
            "Hard",
            [
                f"Let i count {b}-step moves and j count {c}-step moves. The distance requires {b} × i + {c} × j = {a}.",
                f"Place the i unrestricted moves first. Their i + 1 gaps can each hold at most one {c}-step move. Choose j of those gaps.",
                "Feasible (i, j) counts give "
                + (", ".join(f"({k}, {j}) → {n}" for k, j, n in rows) or "no cases")
                + f". The total is {total}.",
                f"Cross-check by the last move. There are {free[a]} sequences ending with a {b}-step move and {limited[a]} ending with a {c}-step move.",
            ],
        )
    if tag == "digit":

        def places(n, place):
            high, r = divmod(n, 10 * place)
            current, tail = divmod(r, place)
            if c == 0:
                if high == 0:
                    return 0
                high -= 1
            return high * place + (
                place if current > c else tail + 1 if current == c else 0
            )

        parts = []
        for i in range(len(str(b))):
            p = 10**i
            parts.append(places(b, p) - places(a - 1, p))
        tally = sum(str(n).count(str(c)) for n in range(a, b + 1))
        return (
            tally,
            tally == sum(parts),
            "Medium",
            [
                f"Count each occurrence of {c} separately, even if the same number contains it twice. Ignore leading zeroes.",
                "At place value p each complete block of 10 × p contributes p matches, excluding leading zeroes. Count any partial block and subtract the prefix before the interval.",
                f"From {a} through {b}, the counts from units upwards are "
                + ", ".join(map(str, parts))
                + f". Their sum is {tally}.",
            ],
        )
    if tag == "cube":
        n = a // b
        answer = comb(3, c) * (2**c) * (n - 2) ** (3 - c)
        check = sum(
            sum(i in (0, n - 1) for i in (x, y, z)) == c
            for x in range(n)
            for y in range(n)
            for z in range(n)
        )
        return (
            answer,
            check == answer,
            "Medium",
            [
                f"There are {a} ÷ {b} = {n} small cubes along each axis.",
                f"Choose {c} of the 3 axes on which a cube touches the outside. Each chosen axis has 2 boundary positions. Each other axis has {n - 2} interior positions.",
                f"The number with exactly {c} painted faces is {comb(3, c)} × {2**c} × {(n - 2) ** (3 - c)} = {answer}.",
            ],
        )
    raise ValueError("Unknown count")
