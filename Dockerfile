FROM node:24-bookworm-slim AS client
WORKDIR /client
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
WORKDIR /srv
COPY uv.lock pyproject.toml ./
RUN uv sync --frozen --no-dev
ENV PATH="/srv/.venv/bin:$PATH" ANONYMIZED_TELEMETRY=False STATELESS_INDEX=1
COPY app/search.py app/domain.py app/
RUN python -m app.search
COPY app/compact.py app/
RUN python -m app.compact
COPY app app
COPY migrations migrations
COPY scripts scripts
COPY data data
COPY alembic.ini ./
COPY --from=client /client/dist ./web/dist
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8765"]
