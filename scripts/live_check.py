"""Exercise a real worker restart and model call in a disposable PostgreSQL schema."""

import os
import secrets
import subprocess
import sys
import time
from contextlib import contextmanager

from sqlalchemy import func, select, text

from app import db
from app.engine import MODEL, available


@contextmanager
def worker(env):
    proc = subprocess.Popen([sys.executable, "-m", "app.jobs"], env=env)
    try:
        yield proc
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=15)


def exercise():
    from app.jobs import enqueue

    if MODEL not in available() or MODEL.startswith("openai:"):
        raise SystemExit("Install a local Ollama model first")
    db.meta.create_all(db.engine)
    job = enqueue(
        "restart-test",
        dict(
            grid=[0, 0, 1, 0, 0, 0, 0, 0, 0],
            model=MODEL,
            mode="Rerank",
            focus="Railway logistics",
        ),
    )

    def wait_for(target, proc):
        until = time.monotonic() + 300
        while time.monotonic() < until:
            if proc.poll() is not None:
                raise RuntimeError("Worker exited early")
            with db.engine.connect() as c:
                row = c.execute(select(db.slots).where(db.slots.c.batch == job)).one()
                if row.status == target:
                    return row
                if row.status == "failed":
                    raise RuntimeError(row.error)
            time.sleep(0.1)
        raise TimeoutError(target)

    with worker(os.environ) as proc:
        original = wait_for("running", proc)
        proc.kill()
        proc.wait()
    # Force the 12-minute expiry in this test schema only.
    with db.engine.begin() as c:
        assert c.scalar(select(func.count()).select_from(db.items)) == 0
        c.execute(
            db.slots.update()
            .where(db.slots.c.id == original.id)
            .values(lease=func.now() - text("interval '1 second'"))
        )
    with worker(os.environ) as proc:
        resumed = wait_for("done", proc)
        assert resumed.id == original.id and resumed.attempt == 2
    with db.engine.connect() as c:
        row = c.execute(db.current()).one()
        assert row.slot == original.id
        body = row.body
        assert (
            body["trace"]["writer"]["response"] and body["trace"]["reader"]["response"]
        )
        assert body["trace"]["digest"] == available()[MODEL]
        print("Recovered one slot on attempt", resumed.attempt, MODEL, flush=True)
        print(body["stem"])
        print(body["steps"][1], row.status, body["checks"]["flags"])


def run():
    schema = "livecheck_" + secrets.token_hex(8)
    url = db.engine.url.update_query_dict({"options": "-csearch_path=" + schema})
    with db.engine.begin() as c:
        c.exec_driver_sql("CREATE SCHEMA " + schema)
    try:
        subprocess.run(
            [
                sys.executable,
                "-c",
                "from scripts.live_check import exercise; exercise()",
            ],
            env=dict(
                os.environ, DATABASE_URL=url.render_as_string(hide_password=False)
            ),
            check=True,
        )
    finally:
        with db.engine.begin() as c:
            c.exec_driver_sql("DROP SCHEMA " + schema + " CASCADE")


if __name__ == "__main__":
    run()
