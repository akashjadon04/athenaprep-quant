"""Necessary upper bounds from a small subset of unambiguous counting language.

A result below the bound is inconclusive. Never replace the draft with this
bound. This check is independent of the generated calculator expressions.
"""

import re

SPAN = re.compile(r"\b(?:from\s+)?(-?\d{1,9})\s+(?:through|to)\s+(-?\d{1,9})\b")
GAP = re.compile(
    r"\b(?:absolute difference (?:of |is )?|differ(?:ing)? by )(at least|greater than|more than) (\d{1,9})\b"
)


def count_warnings(stem: str, result: int) -> list[str]:
    text = " ".join(stem.lower().split())
    if not re.search(
        r"\b(?:how many|number of|count of) (?:distinct )?unordered pairs\b", text
    ):
        return []
    if result < 0:
        return ["A count of pairs cannot be negative."]
    bounds = SPAN.findall(text)
    if (
        len(bounds) != 1
        or not re.search(r"\bdistinct\b", text)
        or re.search(
            r"\b(or|not|except|unless|either|replacement|copies|identical|repeat\w*)\b",
            text,
        )
    ):
        return []
    lo, hi = map(int, bounds[0])
    if hi <= lo:
        return []
    # At a fixed positive gap d, exactly N - d distinct unordered pairs
    # remain. The parity of their sum equals the parity of d.
    n = hi - lo + 1
    first = 1
    gap = GAP.search(text)
    if gap:
        first = max(first, int(gap[2]) + int(gap[1] != "at least"))
    even = bool(re.search(r"\b(even sum|sum (?:that |which )?is even)\b", text))
    odd = bool(re.search(r"\b(odd sum|sum (?:that |which )?is odd)\b", text))
    if odd and even:
        return []
    stride = 2 if even or odd else 1
    if stride == 2 and first % 2 != int(odd):
        first += 1
    terms = len(range(first, n, stride))
    limit = terms * (n - first) - stride * terms * (terms - 1) // 2
    if result <= limit:
        return []
    parity = "odd " if odd else "even " if even else ""
    return [
        f"Counting check failed. Among {n} consecutive labels, each {parity}gap d of at least {first} permits {n} − d pairs. Their total cannot exceed {limit}. The draft gives {result}."
    ]
