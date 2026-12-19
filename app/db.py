import os

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
    create_engine,
    func,
    select,
)
from sqlalchemy.dialects.postgresql import JSONB

engine = create_engine(
    os.environ.get(
        "DATABASE_URL", "postgresql+psycopg://athena:athena@127.0.0.1:55432/athena"
    ),
    pool_pre_ping=True,
)
meta = MetaData()


def pk():
    return Column("id", Integer, primary_key=True)


def created():
    return Column(
        "created", DateTime(timezone=True), server_default=func.now(), nullable=False
    )


batches = Table(
    "batches",
    meta,
    pk(),
    created(),
    Column("request_key", String, unique=True, nullable=False),
    Column("config", JSONB, nullable=False),
)
slots = Table(
    "slots",
    meta,
    pk(),
    created(),
    Column("batch", ForeignKey("batches.id"), nullable=False),
    Column("position", Integer),
    Column("rule", Integer),
    Column("status", String, nullable=False),
    Column("attempt", Integer, nullable=False, default=0),
    Column("lease", DateTime(timezone=True)),
    Column("error", String),
    UniqueConstraint("batch", "position"),
)
items = Table(
    "items",
    meta,
    pk(),
    created(),
    Column("slot", ForeignKey("slots.id"), unique=True),
    Column("revision", Integer, nullable=False),
    Column("status", String, nullable=False),
)
revisions = Table(
    "revisions",
    meta,
    pk(),
    created(),
    Column("item", ForeignKey("items.id"), nullable=False),
    Column("revision", Integer, nullable=False),
    Column("body", JSONB, nullable=False),
    Column("digest", String, nullable=False),
    UniqueConstraint("item", "revision"),
)
events = Table(
    "events",
    meta,
    pk(),
    created(),
    Column("item", ForeignKey("items.id")),
    Column("revision", Integer),
    Column("actor", String),
    Column("action", String),
    Column("detail", JSONB),
)
releases = Table(
    "releases",
    meta,
    pk(),
    created(),
    Column("manifest", JSONB),
    Column("digest", String, unique=True),
    Column("actor", String),
)


def current():
    return select(items, revisions.c.body, revisions.c.digest).join(
        revisions,
        (revisions.c.item == items.c.id) & (revisions.c.revision == items.c.revision),
    )


def history(conn, id, rev, actor, action, **detail):
    conn.execute(
        events.insert().values(
            item=id, revision=rev, actor=actor, action=action, detail=detail
        )
    )
