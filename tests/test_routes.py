from collections import Counter
import pytest
import json
from pathlib import Path
from app.domain import LEVELS
from app.jobs import plan_routes, UnsupportedMix
from app.editorial import classification
from scripts.hard_audit import audit


@pytest.mark.parametrize("grid", [[0, 0, 16] * 3, [3, 3, 2, 2, 3, 3, 3, 2, 3], [1] * 9])
def test_route_before_drawing(grid):
    routes = plan_routes(dict(grid=grid))
    assert len(routes) == sum(grid)
    assert all(classification(i, v)[0] == rank for i, v, rank in routes)
    actual = Counter(i // 6 * 3 + LEVELS.index(rank) for i, _, rank in routes)
    assert grid == [actual[i] for i in range(9)]
    if sum(grid) == 48:
        assert len(set(routes)) == 8


def test_unavailable_target():
    with pytest.raises(UnsupportedMix):
        plan_routes(dict(grid=[0, 0, 16] * 3, variant=0))
    assert plan_routes(dict(grid=[1] + [0] * 8, skill=1, variant=1)) == [(1, 1, None)]


def test_saved_hard_run():
    audit(json.loads(Path("data/hard/report.json").read_text()))


def test_timed_set_capacity():
    from app.lab import Attempt, grade
    from pydantic import ValidationError

    answers = [dict(record=j, answer=-1) for j in range(48)]
    attempt = grade(Attempt(answers=answers))
    assert (
        attempt["total"] == 0 and attempt["maximum"] == 144 and attempt["skipped"] == 48
    )
    with pytest.raises(ValidationError):
        Attempt(answers=answers + [dict(record=49, answer=-1)])


@pytest.mark.parametrize("method", [2, 10, 16, 17])
def test_supply(method):
    from app.stock import assign, stock

    used = set()
    for _ in range(96):
        values = assign(method, 71, used)
        assert (method, tuple(values)) not in used
        used.add((method, tuple(values)))
    with pytest.raises(ValueError):
        assign(method, 71, {(method, x) for x in stock(method)})
