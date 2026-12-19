import hashlib
import json
import logging
import random
import time
from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert

from .db import batches, current, engine, history, items, revisions, slots
from .domain import LEVELS, TOPICS
from .editorial import classification, generate
from .certify import verify as audit
from .engine import available
from .stock import assign
from .variety import setting


def digest(body):
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


class UnsupportedMix(ValueError):
    pass


def plan_routes(config):
    """Persist the exact targets before queueing so retries keep the same mix."""
    rng = random.SystemRandom()
    routes = []
    variant = config.get("variant")
    if config.get("skill") is not None:
        # Explicit method requests use their original catalogue address.
        return [(config["skill"], variant, None)] * sum(config["grid"])
    for cell, count in enumerate(config["grid"]):
        if not count:
            continue
        topic, rank = divmod(cell, len(LEVELS))
        level = LEVELS[rank]
        pool = [
            (i, v, level)
            for i in range(topic * 6, topic * 6 + 6)
            for v in (0, 1)
            if (variant is None or variant == v) and classification(i, v)[0] == level
        ]
        if not pool:
            raise UnsupportedMix(f"No {level} {TOPICS[topic]} route for this target")
        rng.shuffle(pool)
        routes.extend(pool[j % len(pool)] for j in range(count))
    rng.shuffle(routes)
    return routes


def enqueue(key, config):
    routes = plan_routes(config)
    with engine.begin() as conn:
        batch = conn.scalar(
            insert(batches)
            .values(request_key=key, config={**config, "_routes": routes})
            .on_conflict_do_nothing()
            .returning(batches.c.id)
        )
        if not batch:
            old = conn.execute(
                select(batches).where(batches.c.request_key == key)
            ).one()
            if {k: v for k, v in old.config.items() if k != "_routes"} != config:
                raise ValueError("Request key already used")
            return old.id
        conn.execute(
            slots.insert(),
            [
                dict(batch=batch, position=j, rule=i, status="queued")
                for j, (i, _, _) in enumerate(routes)
            ],
        )
        return batch


def prepare(conn, body, exclude=0):
    conn.execute(select(func.pg_advisory_xact_lock(308218)))
    bank = conn.execute(
        current().where(
            items.c.id != exclude, items.c.status.not_in(["rejected", "withdrawn"])
        )
    ).all()
    body["checks"] = audit(body, [b.body for b in bank])
    return "held" if body["checks"]["flags"] else "review"


def save(conn, body, item, revision, status, actor, action, **detail):
    hashed = digest(body)
    conn.execute(
        revisions.insert().values(
            item=item, revision=revision, body=body, digest=hashed
        )
    )
    conn.execute(
        items.update()
        .where(items.c.id == item)
        .values(status=status, revision=revision)
    )
    history(conn, item, revision, actor, action, digest=hashed, **detail)


def add(conn, body, slot=None, actor="worker"):
    return insert_item(conn, body, slot, actor, prepare(conn, body))


def insert_item(conn, body, slot, actor, status):
    item = conn.scalar(
        items.insert()
        .values(slot=slot, status=status, revision=1)
        .returning(items.c.id)
    )
    save(conn, body, item, 1, status, actor, "generated")
    return item


def claim():
    with engine.begin() as conn:
        eligible = or_(
            slots.c.status == "queued",
            and_(slots.c.status == "running", slots.c.lease < func.now()),
        )
        row = conn.execute(
            select(slots)
            .where(eligible)
            .order_by(slots.c.id)
            .with_for_update(skip_locked=True)
            .limit(1)
        ).first()
        if not row:
            return
        if row.attempt >= 3:
            conn.execute(
                slots.update()
                .where(slots.c.id == row.id)
                .values(status="failed", error="Retry budget exhausted")
            )
            return
        config = conn.scalar(select(batches.c.config).where(batches.c.id == row.batch))
        claimed = conn.execute(
            slots.update()
            .where(slots.c.id == row.id)
            .values(
                status="running",
                attempt=row.attempt + 1,
                lease=datetime.now(UTC) + timedelta(minutes=12),
            )
            .returning(*slots.c)
        ).one()
        return claimed, config


def owns_lease(row):
    # Resume resets the retry budget. A delayed writer must also match the
    # timestamp of this precise lease, even when the attempt number repeats.
    return and_(
        slots.c.id == row.id,
        slots.c.status == "running",
        slots.c.attempt == row.attempt,
        slots.c.lease == row.lease,
        slots.c.lease > func.clock_timestamp(),
    )


def work():
    claimed = claim()
    if not claimed:
        return False
    row, config = claimed
    guard = owns_lease(row)
    try:
        if config["model"] not in available():
            raise ValueError("Local model unavailable")
        seed = row.id * 1019 + row.batch * 7
        from .author import key

        with engine.connect() as conn:
            bank = [b.body for b in conn.execute(current())]
            used = {key(b["rule"], b["args"]) for b in bank}
            previous = [b["stem"] for b in bank]
        variant, target = config.get("variant"), None
        if "_routes" in config:
            method, variant, target = config["_routes"][row.position]
            if method != row.rule:
                raise ValueError("Method differs from the saved batch plan")
        collisions = []
        # Re-author only a measured wording or fact collision. Keep every
        # original and its reason. Never retry a bad proof to improve a score.
        for generation in range(3):
            seed_now = seed + 1000003 * generation
            facts = assign(row.rule, seed_now, used)
            focus = config["focus"]
            if facts:
                focus = (
                    "One fixed numerical brief. Use candidate 0 and choose a realistic context. "
                    + setting(
                        row.rule,
                        seed_now,
                        facts,
                        variant if variant is not None else seed_now % 2,
                        previous,
                    )
                    + focus
                )
            body = generate(
                row.rule,
                seed_now,
                config["model"],
                config["mode"],
                focus,
                args=facts,
                banned=used,
                variant=variant,
            )
            if facts:
                body["numerical_brief"] = "fixed-stock-v1"
            if target is not None:
                if (body["level"], body["variant"]) != (target, variant):
                    raise ValueError(
                        "Generated route differs from the saved batch plan"
                    )
                body["target_level"] = target
            with engine.begin() as conn:
                if not conn.scalar(select(slots.c.id).where(guard).with_for_update()):
                    return True
                state = prepare(conn, body)
                if generation < 2:
                    reasons = set(body["checks"]["flags"])
                    if reasons and reasons <= {"Duplicate", "Similar wording"}:
                        collisions.append(body)
                        previous.append(body["stem"])
                        used.add(key(row.rule, body["args"]))
                        continue
                if collisions:
                    body["collisions"] = collisions
                insert_item(conn, body, row.id, "worker", state)
                conn.execute(
                    slots.update()
                    .where(slots.c.id == row.id)
                    .values(status="done", lease=None, error=None)
                )
                break
    except Exception as exc:
        logging.exception("Slot %s failed", row.id)
        with engine.begin() as conn:
            status = (
                "failed"
                if row.attempt >= 3 or isinstance(exc, ValueError)
                else "queued"
            )
            conn.execute(
                slots.update()
                .where(guard)
                .values(
                    status=status,
                    lease=None,
                    error=type(exc).__name__ + ": " + str(exc)[:160],
                )
            )
        time.sleep(2 ** (row.attempt - 1))
    return True


if __name__ == "__main__":
    while True:
        try:
            if not work():
                time.sleep(1)
        except Exception:
            logging.exception("Unable to claim work")
            time.sleep(5)
