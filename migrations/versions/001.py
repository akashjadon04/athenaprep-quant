from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
CREATE TABLE batches (
	id SERIAL NOT NULL,
	created TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	request_key VARCHAR NOT NULL,
	config JSONB NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (request_key)
)

""")
    op.execute("""
CREATE TABLE releases (
	id SERIAL NOT NULL,
	created TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	manifest JSONB,
	digest VARCHAR,
	actor VARCHAR,
	PRIMARY KEY (id),
	UNIQUE (digest)
)

""")
    op.execute("""
CREATE TABLE slots (
	id SERIAL NOT NULL,
	created TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	batch INTEGER NOT NULL,
	position INTEGER,
	rule INTEGER,
	status VARCHAR NOT NULL,
	attempt INTEGER NOT NULL,
	lease TIMESTAMP WITH TIME ZONE,
	error VARCHAR,
	PRIMARY KEY (id),
	UNIQUE (batch, position),
	FOREIGN KEY(batch) REFERENCES batches (id)
)

""")
    op.execute("""
CREATE TABLE items (
	id SERIAL NOT NULL,
	created TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	slot INTEGER,
	revision INTEGER NOT NULL,
	status VARCHAR NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (slot),
	FOREIGN KEY(slot) REFERENCES slots (id)
)

""")
    op.execute("""
CREATE TABLE events (
	id SERIAL NOT NULL,
	created TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	item INTEGER,
	revision INTEGER,
	actor VARCHAR,
	action VARCHAR,
	detail JSONB,
	PRIMARY KEY (id),
	FOREIGN KEY(item) REFERENCES items (id)
)

""")
    op.execute("""
CREATE TABLE revisions (
	id SERIAL NOT NULL,
	created TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	item INTEGER NOT NULL,
	revision INTEGER NOT NULL,
	body JSONB NOT NULL,
	digest VARCHAR NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (item, revision),
	FOREIGN KEY(item) REFERENCES items (id)
)

""")


def downgrade():
    op.drop_table("revisions")
    op.drop_table("events")
    op.drop_table("items")
    op.drop_table("slots")
    op.drop_table("releases")
    op.drop_table("batches")
