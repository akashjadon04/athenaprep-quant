"""Build public evidence in a new, disposable PostgreSQL schema.

The exporter will never read the operator's editorial workspace.
"""

import json
import os
import secrets
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url


def build():
    url = make_url(os.environ["DATABASE_URL"])
    schema = "preview_" + secrets.token_hex(12)
    db = create_engine(url)
    with db.begin() as c:
        c.exec_driver_sql("CREATE SCHEMA " + schema)
    try:
        isolated = url.update_query_dict({"options": "-csearch_path=" + schema})
        env = dict(
            os.environ,
            LOCAL_DESK="1",
            DATABASE_URL=isolated.render_as_string(hide_password=False),
        )
        subprocess.run(
            [sys.executable, "-m", "scripts.initialize"], env=env, check=True
        )
        subprocess.run(
            [sys.executable, "-c", "from scripts.hosted_data import export; export()"],
            env=env,
            check=True,
        )
    finally:
        with db.begin() as c:
            c.exec_driver_sql("DROP SCHEMA " + schema + " CASCADE")


def export():
    from fastapi.testclient import TestClient

    from app import lab
    from app.main import app

    assert (
        make_url(os.environ["DATABASE_URL"])
        .query["options"]
        .startswith("-csearch_path=preview_")
    )
    dst = Path("docs/studio-data")
    dst.mkdir(exist_ok=True, parents=True)

    def put(name, data):
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        assert "/Users/" not in text and "postgresql" + "+psycopg:" not in text
        (dst / (name + ".json")).write_text(text)
        print(name, len(text), flush=True)

    with TestClient(app) as client:

        def get(path):
            result = client.get("/api/" + path)
            result.raise_for_status()
            return result.json()

        desk = get("desk")
        assert (
            not desk["runs"] and not desk["releases"] and len(desk["questions"]) == 72
        )
        items = []
        cards = {}
        for row in desk["questions"]:
            q = get("items/" + str(row["id"]))
            assert all(
                h["actor"] in {"frozen run", "solution editor", "unseen benchmark"}
                for h in q["history"]
            )
            q["trace"] = {
                role: {"seconds": q["trace"].get(role, {}).get("seconds", 0)}
                for role in ("writer", "reader")
            }
            for card in (q["evidence"] or {}).get("cards", []):
                cards[card["id"]] = card
            items.append(q)
        put("items", items)
        assert len(cards) == 18
        put("notes", list(cards.values()))
        for path in (
            "evaluation",
            "study",
            "transfer",
            "benchmark",
            "field-study",
            "skills",
            "runtime",
            "qualification",
            "samples",
            "practice",
            "scope",
        ):
            put(path, get(path))
        answer_bank = {}
        for item in lab.inventory():
            n = item["record"]
            graded = [
                lab.grade(lab.Attempt(answers=[lab.Answer(record=n, answer=a)]))[
                    "items"
                ][0]
                for a in range(4)
            ]
            answer_bank[n] = {k: graded[0][k] for k in ("key", "steps", "reference")}
            answer_bank[n]["notes"] = [g["diagnosis"] for g in graded]
        put("solutions", answer_bank)
        for n in range(36):
            put(
                "bench-" + str(n),
                {
                    fault: lab.experiment(lab.TestEdit(record=n, fault=fault))
                    for fault in (
                        "clean",
                        "wrong_key",
                        "duplicate",
                        "missing",
                        "quantity",
                        "steps",
                        "equivalent",
                        "reference",
                    )
                },
            )


if __name__ == "__main__":
    build()
