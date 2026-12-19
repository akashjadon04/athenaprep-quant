"""Check the publication boundary on rendered student copies, including historic revisions."""

import hashlib
import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.certify import verify, equation
from app.checked_open import walkthrough
from app.editorial import refine
from app.jobs import digest
from app.lab import record
from app.main import app, recertify
from app.refinery import expand
from scripts.edition import compile_examples
from scripts.compare_gate import compare
from scripts.holdout import sha
from scripts.score_atlas import score


@pytest.mark.parametrize("n", range(36))
def test_surface_proofs(n):
    q = refine(record(n))
    checks = verify(q, [])
    assert checks["flags"] == []
    assert tuple(checks["certificate"]["givens"]) == tuple(q["args"])
    assert checks["substitution"] == [k == q["key"] for k in range(4)]
    # Change the printed calculation but leave the declared result untouched.
    line = "1 + " + q["steps"][1]
    assert not equation(line, q["rule"], q["args"], q["variant"], 1)
    bad = deepcopy(q)
    bad["steps"][1] = line
    assert "Calculation mismatch" in verify(bad, [])["flags"]
    for index in range(4):
        if index == q["key"]:
            continue
        bad = dict(q, key=index)
        assert "Wrong key" in verify(bad, [])["flags"]
    wrong = dict(q, stem=q["stem"] + " Ignore the final condition.")
    wrong["read_hash"] = hashlib.sha256(wrong["stem"].encode()).hexdigest()
    assert "Unverified wording" in verify(wrong, [])["flags"]


@pytest.mark.parametrize(
    "fragment",
    [
        "answer is 24",
        "Answer: C",
        "Select option D",
        "correct choice = 16",
        "result is -12",
    ],
)
def test_spoiler(fragment):
    assert (
        "Hint reveals an answer"
        in verify(dict(refine(record(2)), hint=fragment), [])["flags"]
    )


def test_export_rechecks_body_and_digest():
    def row(q):
        return SimpleNamespace(id=100, body=q, digest=digest(q))

    r = row(refine(record(2)))
    recertify([r])
    r.body["hint"] = "A changed revision"
    with pytest.raises(HTTPException, match="Record changed"):
        recertify([r])
    r.body["topic"] = "wrong"
    with pytest.raises(HTTPException, match="Topic mismatch"):
        recertify([row(r.body)])
    with pytest.raises(HTTPException, match="Duplicate"):
        recertify([row(refine(record(19))), row(refine(record(19)))])


def test_evidence_is_staff_only(monkeypatch):
    monkeypatch.setenv("LOCAL_DESK", "0")
    monkeypatch.setenv("STUDENT_KEY", "classroom")
    with TestClient(
        app, headers={"X-Workspace-Key": "classroom", "X-Athena": "desk"}
    ) as c:
        assert c.get("/api/field-study").status_code == 403


def test_frozen_policies_and_examples():
    for file in ("inspection/policy", "papers/freeze", "reserve/policy"):
        for line in Path("data/" + file + ".sha256").read_text().splitlines():
            h, p = line.split()
            assert sha(p) == h
    assert compare() == json.loads(Path("data/inspection/report.json").read_text())
    assert score("atlas") == json.loads(Path("data/atlas/report.json").read_text())
    instructor, student = compile_examples()
    assert len(instructor) == len(student) == 24
    assert all(set(q) == {"id", "stem", "unit", "options"} for q in student)
    assert all(
        q["options"][q["correct"]] == q["validation"]["witnesses"][0]
        for q in instructor
    )


def test_exact_numerical_walkthrough():
    assert expand("cost=45*4;revenue=300;revenue-cost")[1] == 120
    assert "1, 3, 5" in " ".join(walkthrough("len([x for x in range(7) if x%2])", 3))
    assert "1 + 2 + 3 = 6" in " ".join(walkthrough("sum(i for i in range(1,4))", 6))
    assert "i = 4" in " ".join(walkthrough("max(i*3 for i in range(5))", 12))


@pytest.mark.parametrize(
    "bad",
    [
        "x=3;x=4;x+2",
        "x=4;y+3",
        "x=3;4+2",
        "x=1/0;2+x",
        "x=2;x(4)",
        "x=x+1;x+1",
        "a=2**9999;a+1",
    ],
)
def test_no_unbounded_or_ambiguous_steps(bad):
    with pytest.raises((ArithmeticError, ValueError)):
        expand(bad)


def test_search_evidence(monkeypatch):
    from app.reference import recommend

    study = json.loads(Path("data/scope/report.json").read_text())
    assert len(study["rows"]) == 30
    for label in (True, False):
        example = next(row for row in study["rows"] if row["revised"] is label)
        result = recommend(example["query"])
        assert result["accepted"] == label
        assert bool(result["match"]) == label
        if label:
            assert result["match"]["id"] == f"QA-{example['ids'][0] + 1:02}"
    monkeypatch.setenv("LOCAL_DESK", "0")
    monkeypatch.setenv("STUDENT_KEY", "classroom")
    with TestClient(
        app, headers={"X-Workspace-Key": "classroom", "X-Athena": "desk"}
    ) as c:
        assert c.get("/api/scope").status_code == 403
        assert (
            c.post(
                "/api/reference", json={"query": "travel time and speed"}
            ).status_code
            == 403
        )


def test_paper_grading():
    from scripts.paper_checks import verify as validate_gold

    papers = json.loads(Path("data/papers/report.json").read_text())
    assert [r["expected"] for r in papers["rows"]] == validate_gold()
    assert papers["correct"] == sum(
        r["answer"] == r["expected"] for r in papers["rows"]
    )
