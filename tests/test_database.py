"""Uses a real disposable Postgres schema. No public or production rows are altered."""

import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import db, jobs
from app.main import app


@pytest.fixture
def store():
    if not os.environ.get("DATABASE_URL"):
        pytest.skip("Provide a test database")
    schema = "checks_" + secrets.token_hex(8)
    with db.engine.begin() as c:
        c.exec_driver_sql("CREATE SCHEMA " + schema)
    scoped = db.engine.execution_options(schema_translate_map={None: schema})
    db.meta.create_all(scoped)
    import app.main as api

    orig = (jobs.engine, api.engine)
    jobs.engine = api.engine = scoped
    try:
        yield scoped
    finally:
        jobs.engine, api.engine = orig
        with db.engine.begin() as c:
            c.exec_driver_sql("DROP SCHEMA " + schema + " CASCADE")


def test_retry_lease(store):
    config = dict(grid=[1] + [0] * 8, model="athena:4b", mode="Dense", focus="")
    id = jobs.enqueue("integration-test", config)
    assert id == jobs.enqueue("integration-test", config)
    with pytest.raises(ValueError):
        jobs.enqueue("integration-test", {**config, "focus": "different"})
    row, _ = jobs.claim()
    assert not jobs.claim()
    with store.begin() as c:
        c.execute(
            db.slots.update()
            .where(db.slots.c.id == row.id)
            .values(lease=datetime.now(timezone.utc) - timedelta(seconds=1))
        )
    again, _ = jobs.claim()
    assert row.id == again.id and again.attempt == 2
    from sqlalchemy import select

    with store.begin() as c:
        assert not c.scalar(select(db.slots.c.id).where(jobs.owns_lease(row)))
        assert c.scalar(select(db.slots.c.id).where(jobs.owns_lease(again))) == row.id


def test_late_worker_cannot_commit_after_resume(store):
    from sqlalchemy import select

    from app.main import change_batch

    config = dict(grid=[1] + [0] * 8, model="athena:4b", mode="Dense", focus="")
    batch_id = jobs.enqueue("cancel-resume", config)
    old, _ = jobs.claim()
    change_batch(batch_id, "cancel", "author")
    change_batch(batch_id, "resume", "author")
    new, _ = jobs.claim()
    assert old.id == new.id and old.attempt == new.attempt
    with store.begin() as c:
        assert not c.scalar(select(db.slots.c.id).where(jobs.owns_lease(old)))
        assert c.scalar(select(db.slots.c.id).where(jobs.owns_lease(new))) == old.id


def test_release_and_revision(store):
    raw = json.loads(Path("data/first/04.json").read_text())
    with store.begin() as c:
        id = jobs.add(c, raw)
    reviewer = secrets.token_hex(16)
    student = secrets.token_hex(16)
    author = secrets.token_hex(16)
    os.environ.update(REVIEWER_KEY=reviewer, STUDENT_KEY=student, AUTHOR_KEY=author)

    def client(key):
        return TestClient(app, headers={"X-Workspace-Key": key, "X-Athena": "desk"})

    root = client(reviewer)
    reader = client(student)
    path = f"/api/items/{id}"
    assert reader.get(path).status_code == 403
    assert client(author).post("/api/releases").status_code == 403
    assert TestClient(app).post("/api/releases").status_code == 403
    q = root.get(path).json()
    assert q["validation_route"] == "grammar"
    assert q["observed_method"] != q["skill"]
    assert q["checks"]["witnesses"] == ["240"]
    base = dict(revision=1, digest=q["digest"], reason="Integration check")
    action = dict(
        **base, action="approved", answer=q["key"], grades=[2, 2, 2], level=q["level"]
    )
    assert (
        root.post(path + "/decision", json={**action, "grades": [0, 2, 2]}).status_code
        == 409
    )
    assert root.post(path + "/decision", json=action).status_code == 200
    assert root.post("/api/releases").status_code == 200
    assert root.post("/api/releases").status_code == 200
    rid = root.get("/api/desk").json()["releases"][0]["id"]
    link = f"/api/releases/{rid}"
    assert reader.get(link + "/instructor/pdf").status_code == 403
    assert root.get(link + "/instructor/pdf").content.startswith(b"%PDF")
    payload = reader.get(link + "/student/json").json()[0]
    assert set(payload) == {"id", "stem", "unit", "options"}
    assert (
        root.post(
            path + "/decision", json={**action, "action": "withdrawn"}
        ).status_code
        == 200
    )
    assert reader.get(link + "/student/json").status_code == 409
    edit = {
        **base,
        "stem": q["stem"],
        "key": (q["key"] + 1) % 4,
        "options": q["options"],
        "hint": q["hint"],
    }
    assert root.post(path + "/edit", json=edit).json()["status"] == "held"
    assert root.post(path + "/decision", json=action).status_code == 409
    assert root.post(path + "/edit", json=edit).status_code == 409


def test_current_draft_freeze_edit_and_export(store, monkeypatch):
    from app.lab import record
    from app.editorial import refine
    from app.jobs import add

    monkeypatch.setenv("LOCAL_DESK", "1")
    with store.begin() as c:
        number = add(c, refine(record(19)))
    path = f"/api/items/{number}"
    with TestClient(app, headers={"X-Athena": "desk"}) as client:

        def load():
            r = client.get(path).json()
            return r, {
                k: r[k]
                for k in ["revision", "digest", "options", "key", "hint", "stem"]
            } | {"reason": "Automated integration check"}

        q, body = load()
        assert not q["checks"]["flags"]
        original = body["stem"]
        body["stem"] = original.replace(" of equal distance", "")
        assert client.post(path + "/edit", json=body).json()["status"] == "held"
        q, edit = load()
        assert len(q["checks"]["witnesses"]) == 2
        assert client.post(path + "/edit", json=body).status_code == 409

        def approve(q):
            return client.post(
                path + "/decision",
                json=dict(
                    revision=q["revision"],
                    digest=q["digest"],
                    answer=q["key"],
                    action="approved",
                    level=q["level"],
                    grades=[2, 2, 2],
                    reason="Automated integration check",
                ),
            )

        assert approve(q).status_code == 409
        edit["stem"] = original
        assert client.post(path + "/edit", json=edit).json()["status"] == "review"
        q, _ = load()
        assert approve(q).status_code == 200
        assert client.post("/api/releases").is_success
        rid = client.get("/api/desk").json()["releases"][0]["id"]
        link = f"/api/releases/{rid}"
        assert client.get(link + "/instructor/pdf").content.startswith(b"%PDF")
        assert client.get(link + "/student/pdf").content.startswith(b"%PDF")
        assert "steps" not in client.get(link + "/student/json").json()[0]
        assert client.get(link + "/instructor/json").json()[0]["steps"] == q["steps"]


def test_ordered_release_selection(store, monkeypatch):
    from app.editorial import refine
    from app.lab import record

    monkeypatch.setenv("LOCAL_DESK", "1")
    with store.begin() as conn:
        first = jobs.add(conn, json.loads(Path("data/first/04.json").read_text()))
        second = jobs.add(conn, refine(record(19)))
        unapproved = jobs.add(conn, refine(record(20)))

    client = TestClient(app, headers={"X-Athena": "desk"})

    def decision(item_id, action):
        path = f"/api/items/{item_id}"
        q = client.get(path).json()
        return client.post(
            path + "/decision",
            json={
                "revision": q["revision"],
                "digest": q["digest"],
                "reason": "Ordered-release integration check",
                "action": action,
                "answer": q["key"],
                "grades": [2, 2, 2],
                "level": q["level"],
            },
        )

    assert decision(first, "approved").is_success
    assert decision(second, "approved").is_success

    def release(ids):
        return client.post("/api/releases", json={"ids": ids})

    for invalid in ([], [first, first], [str(first)], [True], [2**32]):
        assert release(invalid).status_code == 422
    for unavailable in ([unapproved], [2_147_483_647]):
        assert release(unavailable).status_code == 409

    forward = release([first, second])
    reverse = release([second, first])
    assert forward.is_success and reverse.is_success
    assert forward.json()["digest"] != reverse.json()["digest"]
    sha = reverse.json()["digest"]
    assert release([second, first]).json()["digest"] == sha
    legacy = client.post("/api/releases", json={})
    assert legacy.is_success
    assert legacy.json()["digest"] == forward.json()["digest"]

    releases = client.get("/api/desk").json()["releases"]
    rid = next(row["id"] for row in releases if row["digest"] == sha)
    link = f"/api/releases/{rid}/student/json"
    assert [row["id"] for row in client.get(link).json()] == [second, first]
    assert decision(second, "withdrawn").is_success
    assert client.get(link).status_code == 409
