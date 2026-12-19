from copy import deepcopy
from collections import deque
import json
from pathlib import Path
from random import Random

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from app import portal
from app.challenge import assemble, plan, signature
from app.exam_check import verify
from app.solution_check import check
from app.variety import setting
from scripts.recheck import external, assess_papers
from scripts.challenge_batch import probe


@pytest.mark.parametrize("kind", range(6))
def test_solve_then_mutate(kind):
    for seed in range(1, 11):
        q = assemble(kind, seed, plan(kind, Random(713123 + seed)))
        check(q)
        probe(q)
        assert q["options"][q["key"]] == external(q["stem"])
        changed = deepcopy(q)
        changed["steps"][2] = changed["steps"][2].replace(" ", " 1 ", 1)
        with pytest.raises(ValueError):
            check(changed)
        changed = deepcopy(q)
        changed["steps"][2] = "Trust the author's proposed calculation."
        with pytest.raises(ValueError):
            check(changed)
        q["key"] = True
        with pytest.raises(ValueError):
            verify(q)


def test_saved_six_method_run():
    data = assess_papers()
    assert data["distinct"] == 120 and data["mutations"] == 480
    for q in json.loads(Path("data/challenge_run/report.json").read_text())["rows"]:
        check(q)


def test_underused_context():
    seen = ["At Tulip Stores a desk costs the retailer Rs 3000."] * 2
    s = setting(17, 55, [3000, 15, 20, 25], 0, seen)
    assert ("watch" in s or "bicycle" in s) and "desk" not in s


@pytest.fixture
def client(monkeypatch):
    api = FastAPI()
    api.include_router(portal.router)
    monkeypatch.setattr(portal, "_requests", deque(maxlen=24))
    monkeypatch.setattr(portal, "_recent", deque(maxlen=256))
    with TestClient(api) as c:
        yield c


def test_invalid_public_requests(client):
    for payload in [
        {"method": True},
        {"method": -1},
        {"method": "1"},
        {"method": 6},
        {"method": 1, "prompt": "extra"},
    ]:
        assert client.post("/api/challenge", json=payload).status_code == 422
    assert client.post("/api/challenge", json={"method": 0}).status_code == 403
    assert len(client.get("/api/challenge").json()["methods"]) == 6


def test_busy_and_cooling(client):
    hdr = {"X-Athena": "desk"}
    with portal._lane:
        r = client.post("/api/challenge", json={"method": 4}, headers=hdr)
        assert r.status_code == 429 and "busy" in r.json()["detail"]
    portal._requests.extend([portal.time.monotonic()] * 24)
    assert (
        client.post("/api/challenge", json={"method": 4}, headers=hdr).status_code
        == 429
    )


def test_failed_explanation_releases_lane(client, monkeypatch):
    q = assemble(3, 73, plan(3, Random(1234)))
    bad = deepcopy(q)
    bad["steps"][0] = "Wrong."
    samples = iter([bad, q])
    monkeypatch.setattr(portal, "generate", lambda *args, **kw: next(samples))
    for status in (503, 200):
        r = client.post(
            "/api/challenge", json={"method": 3}, headers={"X-Athena": "desk"}
        )
        assert r.status_code == status
    assert list(portal._recent) == [signature(q["stem"])]
