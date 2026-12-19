"""Exercise authentic frozen material and fresh parameter draws without mock providers."""

from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import json
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.editorial import audit, refine, canonical
from app.lessons import parse, satisfies, quantities
from app.author import briefs, alternatives
from app.lab import record, inventory, experiment, TestEdit as Change
from app.options import distinct
from scripts.score_transfer import calculate
from scripts.holdout import sha


@pytest.mark.parametrize("n", range(36))
def test_revised_solution(n):
    raw = record(n)
    q = refine(raw)
    assert raw == json.loads(Path(f"data/unseen/{n:02}.json").read_text())
    assert parse(canonical(q["stem"])) == (q["rule"], tuple(q["args"]), q["variant"])
    checks = audit(q, [])
    assert not checks["flags"]
    assert checks["witnesses"] == [q["options"][q["key"]]]
    assert sum(checks["substitution"]) == 1
    assert any(s.startswith("Check — ") for s in q["steps"])
    changed = deepcopy(q)
    changed["steps"][-2] += "0"
    assert "Explanation mismatch" in audit(changed, [])["flags"]
    changed["level_reason"] = "No basis"
    assert "Difficulty mismatch" in audit(changed, [])["flags"]
    assert "Duplicate" in audit(q, [raw])["flags"]


@pytest.mark.parametrize("i", range(18))
def test_held_out_numerical_invariants(i):
    for v in range(2):
        for seed in range(2001, 2021):
            args = briefs(i, v, seed, ())[0]
            options, key, notes = alternatives(i, args, v, seed)
            assert len(set(map(Fraction, options))) == 4
            assert Fraction(options[key]) == quantities(i, args, v)[0]
            assert [satisfies(i, args, v, Fraction(x)) for x in options] == [
                k == key for k in range(4)
            ]
            assert notes[key] == "Correct result"


def test_blind_delivery_and_roles(monkeypatch):
    monkeypatch.setenv("LOCAL_DESK", "0")
    monkeypatch.setenv("REVIEWER_KEY", "review-test")
    monkeypatch.setenv("STUDENT_KEY", "student-test")
    with TestClient(
        app, headers={"X-Workspace-Key": "student-test", "X-Athena": "desk"}
    ) as c:
        for route in ("transfer", "practice", "skills", "benchmark"):
            assert c.get("/api/" + route).status_code == 403
        assert (
            c.post(
                "/api/practice/score", json={"answers": [{"record": 1, "answer": 1}]}
            ).status_code
            == 403
        )
        c.headers["X-Workspace-Key"] = "review-test"
        qs = c.get("/api/practice").json()
        assert len(qs) == 84 and len({r["stem"] for r in qs}) == 84
        assert all(
            set(r)
            == {
                "record",
                "topic",
                "level",
                "skill",
                "variant",
                "options",
                "unit",
                "stem",
            }
            for r in qs
        )
        assert all(len(set(r["options"])) == 4 for r in qs)
        rows = [
            {"record": 0, "answer": record(0)["key"]},
            {"record": 1, "answer": (record(1)["key"] + 1) % 4},
            {"record": 83, "answer": -1},
        ]
        score = c.post("/api/practice/score", json={"answers": rows}).json()
        assert (
            score["correct"],
            score["incorrect"],
            score["skipped"],
            score["total"],
        ) == (1, 1, 1, 2)
        assert (
            c.post("/api/practice/score", json={"answers": rows + rows}).status_code
            == 422
        )
        assert (
            c.post(
                "/api/transfer", json={"brief": "too short", "model": "athena:4b"}
            ).status_code
            == 422
        )
        assert (
            c.post(
                "/api/transfer",
                json={
                    "brief": "A long enough brief for a test",
                    "model": "openai:remote",
                },
            ).status_code
            == 422
        )


def test_ambiguity_witness():
    for n in (15, 19):
        out = experiment(Change(record=n, fault="missing"))
        assert len(out["trips"]) == len(out["checks"]["witnesses"]) == 2
        assert "Missing condition" in out["checks"]["flags"]
        for j, t in enumerate(out["trips"]):
            a, b = Fraction(t["first"]), Fraction(t["second"])
            assert (a == b) == (j == 0)
            assert (a / t["a"] == b / t["b"]) == (j == 1)
            assert (a + b) * 60 / Fraction(t["minutes"]) == t["speed"]
        assert not experiment(Change(record=n, fault="clean"))["checks"]["flags"]


def test_reports_and_choice_guard():
    for f, h in json.loads(Path("data/unseen/manifest.json").read_text())[
        "code"
    ].items():
        assert sha(f) == h
    report, paper = calculate()
    assert report == json.loads(Path("data/transfer/report.json").read_text())
    assert paper == json.loads(Path("data/transfer/practice.json").read_text())
    assert len(inventory()) == len(paper) + 36
    assert len(set(distinct([10, 10, 10], 10, [5, 15, 20], 1)[0])) == 4
    with pytest.raises(ValueError):
        distinct([10, 10, 10], 10, [10, 20], 1)


@pytest.mark.parametrize("n,expected", [(0, "4560"), (17, "4781.25")])
def test_commission_check_line(n, expected):
    q = refine(record(n))
    assert f"receives {expected} rupees," in q["steps"][-2]
    for seed in range(60):
        from app.editorial import lesson

        args = briefs(17, seed % 2, seed, ())[0]
        value = Fraction(args[0]) * (100 + args[3]) / 100
        from app.domain import fmt

        assert (
            "receives " + fmt(value) + " rupees," in lesson(17, args, seed % 2, "")[-2]
        )
