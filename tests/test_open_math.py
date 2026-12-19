import ast
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.calculator import calculate
from app.main import app
from app.open_math import classify, prompt
from scripts.blind_score import calculate as score
from scripts.slot_events import timeline


@pytest.mark.parametrize(
    "expression,expected",
    [
        ("4*x - (30-x) = 85", 23),
        ("(80*3+x*2)/(3+2)==86", 95),
        ("5 - x = 2*x+11", -2),
        ("sum(1 for i in range(1,201) if (i%4==0 or i%6==0) and i%9!=0)", 56),
        ("sum(1 for x in range(1,6) for y in range(1,x) if y<x<4)", 3),
        ("len(set(a+b for a in [1,2] for b in [2,3]))", 3),
        ("len({x//3 for x in range(15)})", 5),
        ("20*(25**2-20**2)**0.5", 300),
        ("(27/8)**(1/3)*2", 3),
        ("mode([6,8,7,8,9,6,8])", 8),
        ("(comb(7,3) + perm(3,2))*factorial(3)", 246),
        ("max(x*y for x in range(1,30) for y in range(1,40) if 3*x+2*y==40)", 66),
        ("0.1*10 + (1/3)*3", 2),
        ("numerator(4/6)+denominator(4/6)", 5),
        ("abs(-4) if 4>3 else 1/0", 4),
        ("1 + min(3,4,5)", 4),
        ("floor(3/4)+ceil(3/2)", 2),
    ],
)
def test_exact_math(expression, expected):
    assert calculate(expression) == expected


@pytest.mark.parametrize(
    "expression",
    [
        "1/3",
        "x=x",
        "x+1=x",
        "2*x=1",
        "x**2=9",
        "x+y=3",
        "1/0",
        "inf",
        "foo()",
        "mode([1,2,2,1])",
        "42",
        "sum(1 for x in range(100000))",
        "sum(1 for x in range(300) for y in range(500))",
        "sum(x for x in [1,2] if x.__class__)",
        "sqrt(2)",
        "2**1000000",
        "factorial(1000000)",
        "(1/0)**2",
        "3**(1/3)",
        "min([])",
        "1+2 # hidden",
        "(x := 3)",
        "2**(3**80)",
        "[4][0]",
        "sum(x for x in iter([2,3]))",
    ],
)
def test_reject_invalid_math(expression):
    with pytest.raises(ValueError):
        calculate(expression)


@pytest.mark.parametrize(
    "name", ["blind", "prospective", "extended", "holdback", "frontier"]
)
def test_untouched_trials(name):
    base = Path("data") / name
    report = score(name)
    assert report == json.loads((base / "report.json").read_text())
    assert report["n"] == (12 if name in ("holdback", "frontier") else 24)
    assert all(sum(r) == report["n"] // 3 for r in report["matrix"])
    assert sum(row[3] for row in report["matrix"]) == report["n"] - report["produced"]
    assert (
        report["without_repair"]
        <= report["usable"]
        <= report["correct"]
        <= report["produced"]
    )
    if name in ("holdback", "frontier"):
        for row in report["rows"]:
            trace = json.loads((base / f"{row['id']:02}.json").read_text())["trace"]
            assert trace[0]["prompt"] == prompt("writer", row["brief"])
            if "result" in row:
                assert any(
                    t["prompt"] == prompt("reader", row["result"]["stem"])
                    for t in trace
                )
                assert (
                    row["result"]["reader"]["answer"] == row["answer"]
                    or not row["valid"]
                )


def test_api_rejects_leaked_fields(monkeypatch):
    monkeypatch.setenv("LOCAL_DESK", "1")
    with TestClient(app, headers={"X-Athena": "desk"}) as client:
        for name in ("difficulty", "key", "answer", "solution", "hint"):
            assert (
                client.post(
                    "/api/transfer",
                    json={
                        "model": "athena:9b",
                        "brief": "Write an original integer question here",
                        name: 42,
                    },
                ).status_code
                == 422
            )
        assert len(client.get("/api/transfer").json()["arms"]) == 9


def test_runtime_evidence():
    for kind, n in [("batch", 16), ("open", 8)]:
        d = json.loads(Path(f"docs/load/{kind}-slots.json").read_text())
        assert d["calls"] >= n and d["peak_slots"] == 2
        assert len(d["events"]) == 2 * d["calls"]
        assert (
            timeline(
                [
                    f"slot {('release' if e['event'] == 'stop processing' else 'init_sampler')}: id  {e['slot']} | task {e['task']} | {e['event']}"
                    for e in d["events"]
                ]
            )
            == d
        )


def test_classification():
    assert (
        classify("formula", "7*19000000", "Use the direct rate.", "Find total.")[0]
        == "Easy"
    )
    assert (
        classify("formula", "x+2=9", "Isolate the unknown.", "Find x.")[0] == "Medium"
    )
    assert (
        classify(
            "formula",
            "sum(1 for a in range(7) for b in range(6) if a+b==8)",
            "Count cases.",
            "Find pairs.",
        )[0]
        == "Hard"
    )


def test_no_eval_or_exec():
    for name in ("app/calculator.py", "app/open_math.py"):
        assert not any(
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id in ("eval", "exec", "compile")
            for n in ast.walk(ast.parse(Path(name).read_text()))
        )


def test_new_checks():
    from app.calculator import teaching_steps

    assert (
        calculate("sum(1 for n in range(10,100) if n % sum(int(d) for d in str(n))==0)")
        == 23
    )
    assert "both sides" in teaching_steps("4*x-3=13", 4)[0]
    assert teaching_steps("(12*5-4)/7", 8)[-1].endswith("= 56")
    with pytest.raises(ValueError):
        calculate("sum(1 for n in str(-9))")


def test_provenance():
    from scripts.operations import build

    assert build() + build("repeat-") == json.loads(
        Path("data/runtime.json").read_text()
    )
    for workload in build() + build("repeat-"):
        assert workload["calls"] >= workload["n"] * 2 and workload["peak"] == 2
        assert all(
            0
            <= r["admitted"]
            <= r["running"]
            <= r["finished"]
            <= workload["seconds"] + 0.001
            for r in workload["records"]
        )


def test_quantity_adjustment_vs_direct_formula():
    level, _ = classify(
        "formula",
        "14*25-3",
        "Subtract unsold units.",
        "There are 25 per package and 3 are defective.",
    )
    assert level == "Medium"
    assert (
        classify(
            "formula", "32+(9*35)/5", "Use the standard formula.", "Convert units."
        )[0]
        == "Easy"
    )


@pytest.mark.parametrize(
    "expr",
    [
        "0.100000000000000001 * 10",
        "1e-99999 + 2",
        "1e333+10",
        "x=1.0000000000000000001",
    ],
)
def test_reject_lossy_decimal(expr):
    with pytest.raises(ValueError):
        calculate(expr)


def test_enumeration_examples_are_witnesses():
    from app.calculator import teaching_steps

    expr = "sum(x%3==2 for x in range(1,13))"
    assert teaching_steps(expr, calculate(expr)) == [
        "Matching values of x include 2, 5, 8, 11.",
        "Count one for each match. The search gives 4 in total.",
    ]
    expr = "max(x*(30-x) for x in range(2,16,2) if (30-x)-x>=4)"
    assert (
        teaching_steps(expr, calculate(expr))[-1]
        == "The maximum of 216 is attained when x = 12."
    )


@pytest.mark.parametrize("prefix", ["", "repeat-", "release-"])
def test_real_inference_workloads(prefix):
    root = Path("docs/load")
    preview, queue = [
        json.loads((root / f"{prefix}concurrent-{mode}.json").read_text())
        for mode in ("open", "queue")
    ]
    for workload, n in ((preview, 4), (queue, 8)):
        assert (
            workload["complete"] == workload["verified"] == len(workload["rows"]) == n
        )
        assert workload["poll_errors"] == []
        assert all(r["valid"] and r["transport_ok"] for r in workload["rows"])
    assert preview["overlap"] >= 2
    for row, expected in zip(preview["rows"], (67, 4250, 450, 114), strict=True):
        result = row["result"]
        assert (
            result["review_required"]
            and result["answer"] == result["reader"]["answer"] == expected
        )
        assert result["options"][result["key"]] == expected
        assert all(
            t["tokens"] > 0 and t["finished"] >= t["started"]
            for t in result["inference"]["calls"]
        )
    assert queue["peak_running"] == 2 and queue["growth"] == 8
    assert len({r["digest"] for r in queue["rows"]}) == 8
    for row in queue["rows"]:
        assert row["attempts"] == 1 and row["state"] == "done"
        assert all(row["tokens"][k] > 0 for k in ["reader", "writer"])


@pytest.mark.parametrize("name", ["bridge-one", "bridge-two"])
def test_sustained_transport(name):
    root = Path("docs/load")
    results = json.loads((root / (name + ".json")).read_text())
    check = results["profiles"][0]
    assert results["keepalive"] == 20 and check["concurrency"] == 24
    assert check["seconds"] >= 60 and not check["errors"] and not results["failures"]
    before, after = map(
        json.loads, (root / (name + ".gateway.jsonl")).read_text().splitlines()
    )
    assert after["upstreamErrors"] == before["upstreamErrors"]
    assert after["rejected"] == before["rejected"]
    assert after["connections"] - before["connections"] <= 20
    assert after["accepted"] - before["accepted"] > check["requests"] * 0.9
    assert after["responses"] - before["responses"] == check["requests"] + 11
