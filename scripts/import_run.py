"""Import the captured first attempts without manufacturing editorial decisions."""

import json
from pathlib import Path

from sqlalchemy import func, select

from app.db import current, engine, events, items
from app.editorial import refine
from app.jobs import add, prepare, save
from app.search import index


def seed():
    index()
    with engine.begin() as conn:
        conn.execute(select(func.pg_advisory_xact_lock(308218)))
        if not conn.execute(current().limit(1)).first():
            for file in sorted(Path("data/first").glob("*.json")):
                add(conn, json.loads(file.read_text()), actor="frozen run")
        directory = Path("data/unseen")
        if (directory / "report.json").is_file() and not conn.scalar(
            select(events.c.id).where(events.c.actor == "unseen benchmark").limit(1)
        ):
            for file in sorted(directory.glob("[0-9][0-9].json")):
                body = json.loads(file.read_text())
                if "error" not in body:
                    number = add(conn, body, actor="unseen benchmark")
                    updated = refine(body)
                    status = prepare(conn, updated, number)
                    save(
                        conn,
                        updated,
                        number,
                        2,
                        status,
                        "solution editor",
                        "revised",
                        reason="Shortest-route assessment, copy edit and numerical back-check",
                    )

        # Upgrade only untouched, automatically seeded drafts from the pilot.
        # Keep all prior revisions intact, including the old check sentence.
        previous = select(events.c.item).where(
            events.c.actor == "solution editor", events.c.revision == 2
        )
        for row in conn.execute(
            current()
            .where(
                items.c.id.in_(previous),
                items.c.revision == 2,
                items.c.status == "review",
            )
            .with_for_update(of=items)
        ).all():
            if row.body.get("rule") != 17:
                continue
            q = refine(row.body)
            if q["steps"] == row.body["steps"]:
                continue
            status = prepare(conn, q, row.id)
            save(
                conn,
                q,
                row.id,
                3,
                status,
                "solution editor",
                "revised",
                reason="Reconcile net proceeds with cost plus profit",
            )


if __name__ == "__main__":
    seed()
