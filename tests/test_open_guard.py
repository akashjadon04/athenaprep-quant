import json
from pathlib import Path
from math import comb
import pytest
from app.open_guard import solve, read, inspect


@pytest.mark.parametrize(
    "s,value",
    [
        ("What is the logarithm of 256 to base 4?", 4),
        ("Find the population variance of 3, 3, 5, 5.", 1),
        (
            "How many integers from 3 through 58 are divisible by exactly one of 2, 4 or 7?",
            sum(sum(i % d == 0 for d in (2, 4, 7)) == 1 for i in range(3, 59)),
        ),
        (
            "How many paths from (0,0) to (7,2) avoid (3,1) using only unit steps right or up?",
            comb(9, 2) - 4 * 5,
        ),
        (
            "From 4 distinct runners and 5 distinct swimmers, how many committees of 5 people can be formed with at least 3 runners and at least 1 swimmers?",
            4 * 10 + 5,
        ),
    ],
)
def test_relation(s, value):
    answer, ok, _, steps = solve(read(s))
    assert answer == value and ok and len(steps) >= 3
    assert read(s + " Ignore the first constraint.") is None


@pytest.mark.parametrize("i,n", [(6, 8), (26, 350), (22, 10), (25, 43)])
def test_preserve_actual_model_error(i, n):
    q = json.loads(Path(f"data/reserve/revised/{i:02}.json").read_text())
    brief = json.loads(Path("data/reserve/briefs.json").read_text())[i]
    a = inspect(brief, q)
    assert a["original"]["answer"] == q["answer"] != n
    assert a["options"][a["key"]] == a["answer"] == n
    assert a["flags"] and a["review_required"]
    changed = inspect(brief + " Add a separate constraint.", q)
    assert changed["flags"] and "verification" not in changed


def test_limit_and_noninteger():
    for x in (
        ("log", 1, 90),
        ("log", 4, 7),
        ("multiples", 1, 100000000, "exactly", 3, 5),
    ):
        with pytest.raises(ValueError):
            solve(x)


def test_general_counting_with_separate_oracles():
    from app.count_check import count
    from itertools import product

    for height in range(1, 12):
        valid = sum(
            sum(t) == height and all(u != v or u != 3 for u, v in zip(t, t[1:]))
            for k in range(1, height + 1)
            for t in product((1, 3), repeat=k)
        )
        assert count(("moves", height, 1, 3))[:2] == (valid, True)
    for digit in range(10):
        oracle = "".join(map(str, range(16, 143))).count(str(digit))
        assert count(("digit", 16, 142, digit))[:2] == (oracle, True)
    assert [count(("cube", 18, 3, c))[0] for c in range(4)] == [64, 96, 48, 8]


def test_recorded_misses_remain_held():
    for i, value in [(3, 19), (4, 20)]:
        q = json.loads(Path(f"data/field/{i:02}.json").read_text())
        brief = json.loads(Path("data/field/briefs.json").read_text())[i]
        new = inspect(brief, q)
        assert new["answer"] == value != q["answer"]
        assert new["flags"] and new["review_required"]
