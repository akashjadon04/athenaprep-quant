import json
from fractions import Fraction
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app.domain import RULES, parameters, proof, read_stem, solve
from app.engine import audit, choice_set, parse_option
from app.search import index


@pytest.mark.parametrize("i", range(len(RULES)))
def test_all_reference_inputs(i):
    for a in RULES[i].examples:
        assert read_stem(RULES[i].render(a)) == (i, a, "distance")
        assert proof(i, a) == [solve(i, a)[0]]


@given(st.integers(0, 17), st.integers(1, 1000000))
@settings(max_examples=300, deadline=None)
def test_options_and_proof(i, seed):
    args = parameters(i, seed)
    choices, key = choice_set(i, args, seed)
    assert len(set(choices)) == 4
    assert proof(i, tuple(args)) == [Fraction(choices[key])]
    assert all(Fraction(v) >= 0 for v in choices)


def test_hidden_distance():
    args = (60, 40, 15, 45)
    assert proof(4, args) == [180]
    assert proof(4, args, "time") == [Fraction(225, 2)]
    assert proof(4, args, "missing") == [180, Fraction(225, 2)]
    assert parse_option("180000 m", "km") == 180
    assert parse_option("1/2", "h") == Fraction("0.5")
    with pytest.raises(ValueError):
        parse_option("123+5", "km")
    with pytest.raises(ZeroDivisionError):
        parse_option("1/0", "km")


def test_real_model_regressions():
    records = ["first/03", "first/14", "first/32", "trials/athena-9b/7"]
    for name in records:
        assert audit(json.loads(Path("data/" + name + ".json").read_text()), [])[
            "flags"
        ]
    assert (
        "Percentage unit mismatch"
        in audit(json.loads(Path("data/trials/athena-9b/7.json").read_text()), [])[
            "flags"
        ]
    )


def test_samples():
    rows = json.loads(Path("data/samples.json").read_text())
    assert len(rows) == 24
    for r in rows:
        source = json.loads((Path("data") / r["source"]).read_text())
        assert (
            Fraction(r["options"][r["key"]])
            == Fraction(r["answer"])
            == solve(source["rule"], source["args"])[0]
        )
        assert len(r["steps"]) >= 2


def test_provenance():
    row = json.loads(Path("data/first/00.json").read_text())
    assert "Reference mismatch" not in audit(row, [])["flags"]
    row["evidence"]["cards"][0]["source"] = "https://example.invalid/invented"
    assert "Reference mismatch" in audit(row, [])["flags"]
    del row["evidence"]
    assert "Missing reference" in audit(row, [])["flags"]


def test_frozen_vectors():
    import numpy as np

    ix = index()
    cards = ix.search("Effect of successive discounts on a reduced price", "Rerank")[
        "cards"
    ]
    assert "QA-15" in {c["id"] for c in cards}
    result = ix.nearest(
        "two legs of equal distance",
        ["cost after discount", "two legs of equal distance"],
    )
    assert result["score"] == pytest.approx(1)
    for query in ("dilution by adding water", "reverse discount", "travel time"):
        scores = ix.vec @ ix.vector(query)
        assert ix.search(query, "all")["Dense"][:3] == np.argsort(-scores)[:3].tolist()


def test_replay_artifacts():
    from app.main import evaluation

    report = evaluation("reviewer")
    assert len(report["first"]) == 36
    assert len(report["cases"]) == 72
    assert all(c["correct"] for c in report["cases"])
    assert len(report["queries"]) == 96
    assert len(report["comparisons"]) == 18
    assert sum(not x["flags"] and not x["label"]["valid"] for x in report["first"]) == 4
