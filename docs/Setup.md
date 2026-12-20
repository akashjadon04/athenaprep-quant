# Running AthenaPrep

[Back to the project](../README.md) · [Hosted prototype](https://athenaprep-quant.vercel.app/)

## Run locally

Use Python 3.12, uv, Node.js 24 with npm, GNU Make and PostgreSQL 17. Install Ollama only for fresh inference. The tested machine was an Apple M1 Pro with 16 GB of unified memory. The source archive excludes dependencies, model weights, live database files and credentials.

### See the captured run

From the repository root, start an empty local PostgreSQL database. With Docker available, the included service supplies the default database on loopback port 55432.

~~~sh
docker compose up -d --wait postgres
make replay
~~~

With an existing PostgreSQL service, export `DATABASE_URL` pointing at a dedicated empty database instead. Use `postgresql+psycopg://USER:PASSWORD@HOST:PORT/DATABASE`. The account needs migration privileges. Run `make replay` from the same shell.

Open [the dashboard](http://localhost:8765) or [the API explorer](http://localhost:8765/docs). Setup installs locked dependencies, builds the UI, checks the two retrieval models, migrates the schema and imports 36 initial drafts and 36 new ones with versioned editorial improvements into an empty bank. Allow network access on the first run for packages, tokenizer data and about 225 MB of retrieval weights. Subsequent starts use `make demo`. Stop the foreground server with Ctrl+C.

The lab reads captured model responses. The desk runs current checks when it imports the bank. If Ollama is absent, existing evidence, review, controlled wording and exports remain available. New batches are disabled. Legacy free-form stem changes require a fresh reader call. Unsupported edits to controlled questions are held. A running server and worker use the same exported configuration. Environment variables are read from the shell. [.env.example](../.env.example) documents them.

### Generate new questions without an API key

Start the installed Ollama service on its default local port. Skip `ollama serve` if it is already running. From a second terminal in the repository, import one or both of the tested quantizations, then start the worker.

~~~sh
uv run --frozen python -m scripts.prepare_model 4B
uv run --frozen python -m scripts.prepare_model 9B
make worker
~~~

Allow about 8 GB for both weight sets plus temporary download space. The importer verifies SHA-256 before creating `athena:4b` and `athena:9b`. The first-attempt bank used 4B. The studio prefers 9B when installed. With a non-default service, set `OLLAMA_HOST` for its CLI and `OLLAMA_URL` for the application. Use one worker on a memory-constrained host.

Choose **Generation studio**, set the nine counts, add an optional scenario focus and generate. A slot uses two model calls before retries. Review the status in Batch history. Cancelling stops new work and discards an in-flight result. Resume requeues cancelled or failed slots. Inference can finish after cancellation. A model failure never inserts a sample in its place.

### Docker Desktop

Use `make docker` from the repository root with Node 24 and host Ollama available. This builds the image, waits for migrations and readiness, and starts a connection pool on localhost port 8765. The web container runs as UID 10001. The underlying Compose port defaults to 18765 through this target. Direct Compose usage bypasses the pool. With two open terminals, set the same environment in each. See [tested settings, workload and limitations](Release-checks.md#reproducing-the-load).

Check both `/health/ready` and `/api/models`. The second check requires Ollama to be reachable via `host.docker.internal`. Set `ATHENA_DOCKER_OLLAMA` for a custom port. Stop the gateway with Ctrl+C, then use `docker compose down` for the same project. The database uses a named volume. Keep this trusted workstation configuration on loopback.

## Run a batch

In the hosted studio, **Download batch settings (JSON)** saves the request
configuration. It does not run generation or contain completed questions.
To use that exact request, start the local studio and Ollama worker above,
make sure the selected model is installed, and post the downloaded file
to the local batch endpoint:

```sh
curl --fail-with-body http://localhost:8765/api/batches \
  -H 'Content-Type: application/json' -H 'X-Athena: desk' \
  --data-binary @athena-batch.json
```

Use the hosted **CAT challenge** for one fresh question without local setup.

## API example

The grid is ordered by Motion, Mixtures and Percentages. Each row contains Easy, Medium and Hard counts. Between 1 and 48 items are accepted. Use a new request key for each intentional batch. Reusing a key with identical input returns the same batch ID.

~~~sh
curl --fail-with-body http://localhost:8765/api/batches \
  -H 'Content-Type: application/json' -H 'X-Athena: desk' \
  --data-binary @docs/batch.json
~~~

The response contains the database ID, for example `{"id":1}`. Read `GET /api/desk` for progress and `GET /api/items/{id}` for a particular revision. The [OpenAPI contract](../web/openapi.json) and [generated client schema](../web/src/schema.ts) cover write payloads. A [captured model result](../data/first/04.json) includes both prompts, model digest, raw responses, reference cards, timings, options, key and solver results. The sample [JSON Schema](sample.schema.json) describes [JSON Lines](../data/samples.jsonl), one worked example per line. Keys are zero-based and numeric values are strings to preserve exact fractions.

## Additional experiments

Open **Evaluation lab → New types → Try a new integer-answer brief**. Free-form starts with a problem brief alone. The local writer constructs the stem, choices and arithmetic. A separate call reads the stem. Inspect the calculated steps, estimated level and any disagreement. A reference-assisted mode is available separately. All custom experiments are staff-only and excluded from release. See [example request](custom-request.json), [captured reference-assisted response](custom-response.json) and [free-form failure](Preview-failure.json).

~~~sh
curl --fail-with-body http://localhost:8765/api/transfer \
  -H 'Content-Type: application/json' -H 'X-Athena: desk' \
  --data-binary @docs/custom-request.json
~~~

## Original baseline and tests

The following table describes the original free-writing pipeline. The [first report](Technical-report.pdf), [original samples](../data/samples.json) and [original release demo](AthenaPrep-Demo.mp4) are historical controls.

| Question | Measured result | What to inspect |
|---|---|---|
| How well did the writer perform? | 25 of 36 usable as written under an unblinded assistant audit. Mean explanation score 4.19/6. | [Audit](../data/audit.json) and [raw responses](../data/first) |
| Did validation catch the bad wording? | The original checks caught 7 of 11 issues and flagged 11 of 25 usable questions. Updated checks caught the other four on the same examples. | [Scorecard](../data/scorecard.json) and [regressions](../tests/test_domain.py) |
| Did difficulty match? | 21/25 agreement, macro F1 0.806. Eleven items were unrateable. | Select a confusion-matrix cell in the lab. |
| Were methods retrieved? | Reranking placed the expected card in the first three for 18/18 in-scope queries. Only 2/6 unrelated queries were declined. | [Development and held-out queries](../data/retrieval.json) |
| Did retrieval help generation? | Hybrid gained one automated pass and lost one against no retrieval. Sixteen of 18 pairs tied. | [Paired records](../data/paired) and [counts](../data/comparisons.json) |
| Are common failures reproducible? | All 54 injected defects triggered their intended flags. All 18 clean controls passed. | [Controlled cases](../data/challenge.json) |

The historical 24 worked examples cover eight per topic and eight per target level. Eleven have wording corrections. Each record links back to its first attempt. The dataset is for evaluation. No human approval, student calibration or independent grading is claimed. The demonstration uses a disposable database and a scripted approval.

~~~sh
make test
uv run --frozen playwright install chromium --only-shell
make browser
make evaluate
uv run --frozen python -m scripts.samples
make live-test
~~~

* **test** runs property, regression and PostgreSQL integration tests plus the TypeScript production build. Use a dedicated test database with schema creation privileges. The integration tests scope their own tables.
* **browser** opens a temporary server and real Chromium with inference disconnected. It checks all eight pages, answer recovery, selection download, live validation on edited copies, keyboard search, filters, viewport changes, themes, reduced motion and touch review.
* **evaluate** reruns retrieval and injected defects and recomputes the original comparison tables from saved calls. It writes reports under `data/`. It checks the frozen source hashes, recomputes the new challenge reports, verifies 48 reference answers in Python and rebuilds the 84-item collection. Latencies vary. **scripts.samples** rebuilds the export and explicit editorial annotations from the captured bank.
* **live-test** requires a running local model. It terminates a worker after claim, advances lease expiry in an isolated schema, and verifies a second worker commits exactly one genuine result. Set `ATHENA_MODEL=athena:4b` if only 4B is installed.

## Access and release rules

`make demo` and Compose enable a single local reviewer. This bypass is only for a trusted loopback workstation. For key-based operation, set `LOCAL_DESK=0`, export distinct random `AUTHOR_KEY`, `REVIEWER_KEY` and `STUDENT_KEY` values, and start `uv run --frozen uvicorn app.main:app --port 8765` directly. The desk accepts a workspace key for the tab. Clients send it as `X-Workspace-Key`. Writes require `X-Athena: desk` as well.

Authors can inspect, generate and revise. Reviewers can also decide, withdraw and snapshot. Students can only fetch a student release by URL and key. The server emits four fields per student JSON record, comprising ID, stem, options and unit. Instructor downloads include the key and worked solution. A withdrawal or changed revision blocks access to the old snapshot. Previously downloaded files cannot be recalled.

Read [the engineering notes](Architecture.md) for method boundaries, operating limits and a rollout checklist.


## Reviewer site

On a machine with Python 3.12, uv and Node 24, the following starts a local copy of the reviewer service without PostgreSQL or Ollama.

~~~sh
npm ci --prefix web
make preview
~~~

Open [the full public studio](http://localhost:8766/) or [the sample explorer](http://localhost:8766/review.html#solve). The pinned model is verified and used on the server. Use `make challenges` to provision it for the full studio. For a portable archive run `python3 -m scripts.portable AthenaPrep-Reviewer.zip`. Extract it and open `AthenaPrep/Open.html` with the PDFs and video in the same directory. The archive works offline with recorded evidence only.

The tab-local experience reads [published inputs](studio-data) built from the tracked first and unseen runs. Rebuild those inputs only when the bank or solver changes. After `make setup`, run `uv run --frozen python -m scripts.hosted_data` with a dedicated PostgreSQL database and schema creation privileges. It initializes a new random schema, checks the seed actors and item count, exports evidence and removes only its temporary schema. No running private workspace is queried. Rebuild with `make preview`.

To test a running preview, install Chromium with `uv run --frozen playwright install chromium`. Then run `uv run --frozen python -m scripts.hosted_check` and `uv run --frozen python -m scripts.layout_check http://localhost:8766/`. The first test generates a real challenge, solves its printed text, checks export separation and verifies withdrawal in an isolated tab. The second visits eight pages across four widths in both themes.

For static hosting of the smaller sample explorer run `python3 -m http.server 8766 --bind 127.0.0.1 --directory docs`. Rebuild the site after changing the source with `cd web && node preview.mjs` and the README artwork with `cd web && node readme-art.mjs` from the repository root.

The hosted deployment contains the public files, six small application modules, and a single FastAPI router. The build input omits model weights, project credentials and database files. The first valid request on each new Vercel instance fetches the pinned tokenizer and model to the server's temporary storage and verifies their digests. Subsequent requests can reuse the instance cache. This can cause a startup delay. If verification or inference fails the application shows an error and keeps the recorded exercise visible. The public service does not contact the local workstation or use an inference API key.
