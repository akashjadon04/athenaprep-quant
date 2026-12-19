export DATABASE_URL ?= postgresql+psycopg://athena:athena@127.0.0.1:55432/athena

.PHONY: setup demo worker evaluate test schema browser replay live-test challenges preview

setup:
	uv sync --frozen
	npm ci --prefix web
	npm run build --prefix web
	uv run --frozen python -m app.search
	uv run --frozen python -m scripts.initialize

replay: setup demo

challenges:
	uv run --frozen python -m app.compact

preview: challenges
	npm run build --prefix web
	cd web && node preview.mjs
	uv run --frozen python -m scripts.prepare_site
	cd site && SERVE_REVIEWER=1 ../.venv/bin/python -m uvicorn api.challenge:app --host 127.0.0.1 --port 8766

live-test:
	uv run --frozen python -m scripts.live_check

browser:
	uv run --frozen python -m scripts.browser_check

demo:
	LOCAL_DESK=1 uv run --frozen uvicorn app.main:app --port 8765

worker:
	uv run --frozen python -m app.jobs

evaluate:
	uv run --frozen python -m scripts.evaluate
	uv run --frozen python -m scripts.score_unseen
	uv run --frozen python -m scripts.score_transfer
	uv run --frozen python -m scripts.blind_score
	uv run --frozen python -m scripts.operations
	uv run --frozen python -m scripts.collection
	uv run --frozen python -m scripts.compare_gate
	uv run --frozen python -m scripts.score_atlas
	uv run --frozen python -m scripts.papers
	uv run --frozen python -m scripts.scope
	uv run --frozen python -m scripts.edition
	uv run --frozen python -m scripts.paper_checks
	uv run --frozen python -m scripts.roundtrip
	uv run --frozen python -m scripts.hard_audit
	uv run --frozen python -m scripts.stock_audit
	uv run --frozen python -m scripts.recheck
	uv run --frozen python -m scripts.score_field
	uv run --frozen python -m scripts.confirm_challenge

test:
	uv run --frozen pytest -q
	npm run build --prefix web

schema:
	uv run --frozen python -c 'import json; from app.main import app; print(json.dumps(app.openapi()))' > web/openapi.json
	npm run schema --prefix web

.PHONY: docker
docker:
	ATHENA_PORT=$${ATHENA_PORT:-18765} docker compose up -d --build --wait
	node scripts/docker-gateway.mjs
