import json
from itertools import combinations
from pathlib import Path

import pytest

from app.count_bounds import count_warnings


@pytest.mark.parametrize("word", ["odd", "even", ""])
@pytest.mark.parametrize("start,stop", [(-7, -1), (-5, 12), (1, 13), (2, 40)])
def test_compare_against_all_pairs(word, start, stop):
    for gap in range(stop - start + 3):
        s = f"How many unordered pairs of distinct integers from {start} through {stop} have an absolute difference of at least {gap}"
        if word:
            s += f" and an {word} sum"
        expected = sum(
            b - a >= gap and (not word or (a + b) % 2 == int(word == "odd"))
            for a, b in combinations(range(start, stop + 1), 2)
        )
        assert not count_warnings(s, expected)
        assert count_warnings(s, expected + 1)


def test_replay_independent_failure():
    item = json.loads(Path("data/frontier/11.json").read_text())
    assert item["answer"] == item["reader"]["answer"] == 66
    assert "cannot exceed 36" in count_warnings(item["stem"], item["answer"])[0]
    assert not count_warnings(item["stem"], 36)


def test_unsupported_language_is_inconclusive():
    assert not count_warnings(
        "How many ordered pairs of distinct numbers from 4 to 5?", 2
    )
    assert not count_warnings(
        "How many unordered pairs of distinct cards from 1 to 10 have an odd sum or are adjacent?",
        40,
    )


def test_conflict_stays_visible_after_same_model_repeats_answer():
    from app.calculator import calculate
    from app.open_math import disagreement

    item = json.loads(Path("data/frontier/10.json").read_text())
    results = [json.loads(r["response"]) for r in item["trace"]]
    answers = [calculate(r.get("b_expression", r.get("c_expression"))) for r in results]
    assert answers == [4, 8, 8]
    assert "Writer 4, separate reader 8, recheck 8" in disagreement(*answers)
