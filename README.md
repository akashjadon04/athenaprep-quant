# AthenaPrep · CAT Quant Question Studio

A local Python prototype for writing and reviewing Quantitative Aptitude questions. The controlled author covers 18 methods with two targets each. The separate open experiment can try unfamiliar problems. Its output has no publication path.

**Read the baseline first.** The earlier [36/36 confirmed keys](data/unseen/report.json) were on supported forms, with 32 acceptable explanations and 29 level matches. The [fifth unfamiliar set](data/frontier/report.json) produced 9/12 usable drafts. [Reranking](data/retrieval.json) declined only 2 of 6 unrelated queries and [paired retrieval](data/comparisons.json) gained one pass and lost one. The [84 worked examples](data/study.json) are curated and have no academic approval.

[Six-page report](docs/AthenaPrep-Submission.pdf) · [Captioned demo](docs/AthenaPrep-Submission.mp4) · [Requirement map](docs/Submission.md) · [24 new worked examples](docs/AthenaPrep-24-Verified.pdf) · [Student JSON](data/inspection/student.json) · [Instructor JSON](data/inspection/instructor.json) · [Architecture](docs/Architecture.md)

| Evidence | Earlier policy → candidate on identical inputs |
|---|---|
| [24 controlled items and 12 defects](data/inspection/report.json) | 24 → 24 valid passes, 8 → 12 defects held. Zero wrong numerical keys among 28 → 24 passes. Twelve known defect types, with one example each. |
| [48 development briefs](data/atlas/report.json) | Usable 26 → 25. Correct keys 36 → 37. Difficulty 29 → 33. The explanation regression prompted a new version and a separate test. |
| [36 final open briefs](data/reserve/report.json) | 19/36 usable and 25/36 correct under both policies. Level matches 28 → 29. Wrong keys among unflagged drafts 1/20 → 2/21. |
| [30 fresh retrieval probes](data/scope/report.json) | Unrelated requests declined 1 → 9 of 12. Top-three hits 17 → 13 of 18. Reference lookup is advisory. |
| [Ten adapted CAT problems](docs/Past-papers.md) | One matching proposed key, six failures to produce a checkable draft, four conflicting readings. No releases. This development diagnostic uses paraphrased conditions and integer targets. |
| [Calculation stress test](data/inspection/stress.json) | 1,800 deterministic draws, 1,528 unique method, target and value combinations, 7,200 choices. These reuse the supported grammar. |
| [Operational evidence](docs/load/) | 5,020 requests with zero errors. Four concurrent 9B previews, eight queued 4B jobs. Another 2,021 HTTP requests during 48 Hard generations with zero errors. |

The system is suitable for supervised local evaluation. Open generation, difficulty estimates and model-authored hints need expert scrutiny. A second call to the same model can repeat a mistake. No API key or paid service is required.

![The local dashboard with its real editorial queue](docs/Overview.png)

## Start with the evidence

Open the **CAT challenge** in the reviewer site to switch between all 120 initial exercises and the separate 360-item follow-up. The [reviewer guide](docs/Submission.md) maps the assignment to its evidence. See the [local verification record](docs/Submission-checks.txt) and [bundle notices](docs/Third-party-notices.txt).

| Test | Outcome | Boundary |
|---|---|---|
| [Hard queue](data/qualification/summary.json) | 120/120 correct final keys, 99 initially clear, 114 clear after bounded redraws. Six held for similar wording. | 152 drafts, 304 real writer or reader calls, eight routes, two workers. The 119-clear target was missed. |
| [CAT-style set](data/challenge_run/report.json) | 120 distinct numerical briefs, 120 matching keys, 480 rejected changes | Six methods inspired by [two papers](docs/Past-papers.md). Numerical variation within each form. |
| [Follow-up](data/confirm/report.json) | 360/360 verified, 2160 rejected edits in 707.25 seconds | Original 120 signatures excluded. Wording and numbers in steps checked. |
| [Free-form replay](data/field/regression.json) | 25 → 29 correct proposed keys of 36. Unflagged errors 2/21 → 0/19. | New checks developed after reading the failures. Corrections stay out of releases. |
| [New free-form sample](data/field/diagnostic.json) | 7/8 drafted, 5/8 correct keys. 1 wrong among 3 unflagged. | Additional small 4B diagnostic. Different model size from the earlier 9B test. |

<details>
<summary>Inspect one failure and its correction</summary>

For the logarithm of 6561 to base 3, the [writer and reader](data/reserve/revised/06.json) both returned 81. Repeated division gives eight divisions by 3. Raising 3 to the eighth power recovers 6561. The corrected solution and original error are both visible. Corrected drafts still require human review.

</details>

<details>
<summary>Trace the authoring and approval process</summary>

```mermaid
flowchart LR
  B[Brief and target] --> A[Local author]
  A --> S[Student wording]
  S --> G{Independent proof}
  G -->|Unknown or failed| H[Hold with reason]
  G -->|One correct option| R[Blind human review]
  R -->|Revise| S
  R -->|Approve| D[Recheck revision on export]
  O[Open experiment] --> E[Staff evidence only]
```

[Sample request](docs/batch.json) · [Model trace](data/inspection/items/04.json) · [Approval tests](tests/test_certification.py) · [Historical failures](docs/Release-checks.md)

</details>

## A two-minute review

1. Open **Validation bench → Original**. The unique total is 378 km. Select **Wrong key**, then **Missing condition**. Scrub or replay the two journeys. Restoring equal distances leaves one witness.
2. Open **Evaluation lab → Release evidence**. Inspect the paired holds, final blind set and development misses. Download a result sheet. The **Retrieval** tab supports live local reference lookup.
3. Open **Generation studio** with a local model running. Select a skill and difficulty mix, then run the batch. In **Review desk**, solve a draft before revealing the key, rate the reasoning and inspect substitutions. **Releases** accepts approved revisions only.
4. **Practice room** offers timed sets on a separate study collection. No practice attempt approves a question. Earlier experiments and failed deployments are documented in the [verification history](docs/Release-checks.md).


### Interactive reviewer experience

To create a portable copy from a checkout, run `python3 -m scripts.portable AthenaPrep-Reviewer.zip`. Extract the archive and open **AthenaPrep/Open.html** in a modern browser. Leave the PDF and video alongside it. All recorded examples and the live mathematical journey work offline. The portable copy never contacts a model. The next option enables live server-side inference.

After installing dependencies, use `make preview` for [the self-contained reviewer site](http://localhost:8766). It verifies and provisions the small server-side model once. Open **CAT challenge**, pick a reasoning task, generate and answer a new question, and download its proof. In **Hard batch**, expand the 120-question strip to inspect holds and earlier attempts. The same challenge is available in the main studio after `make challenges`. No reviewer browser downloads weights.

For recorded evidence alone use `python3 -m http.server 8766 --bind 127.0.0.1 --directory docs`. Static mode needs no model, database or build. To rebuild the interactive evidence after changing the client run `cd web && node preview.mjs`. All examples are screening material for review.

The latest [development replay](data/field/followup.json) corrected two additional keys after the eight new briefs were graded. It produced 7/8 correct keys, with one missing draft. That score measures the fixes on known problems. The first-run score remains 5/8.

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

The lab reads captured model responses. The desk runs current checks when it imports the bank. If Ollama is absent, existing evidence, review, controlled wording and exports remain available. New batches are disabled. Legacy free-form stem changes require a fresh reader call. Unsupported edits to controlled questions are held. A running server and worker use the same exported configuration. Environment variables are read from the shell. [.env.example](.env.example) documents them.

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

Use `make docker` from the repository root with Node 24 and host Ollama available. This builds the image, waits for migrations and readiness, and starts a connection pool on localhost port 8765. The web container runs as UID 10001. The underlying Compose port defaults to 18765 through this target. Direct Compose usage bypasses the pool. With two open terminals, set the same environment in each. See [tested settings, workload and limitations](docs/Release-checks.md#reproducing-the-load).

Check both `/health/ready` and `/api/models`. The second check requires Ollama to be reachable via `host.docker.internal`. Set `ATHENA_DOCKER_OLLAMA` for a custom port. Stop the gateway with Ctrl+C, then use `docker compose down` for the same project. The database uses a named volume. Keep this trusted workstation configuration on loopback.

## API example

The grid is ordered by Motion, Mixtures and Percentages. Each row contains Easy, Medium and Hard counts. Between 1 and 48 items are accepted. Use a new request key for each intentional batch. Reusing a key with identical input returns the same batch ID.

~~~sh
curl --fail-with-body http://localhost:8765/api/batches \
  -H 'Content-Type: application/json' -H 'X-Athena: desk' \
  --data-binary @docs/batch.json
~~~

The response contains the database ID, for example `{"id":1}`. Read `GET /api/desk` for progress and `GET /api/items/{id}` for a particular revision. The [OpenAPI contract](web/openapi.json) and [generated client schema](web/src/schema.ts) cover write payloads. A [captured model result](data/first/04.json) includes both prompts, model digest, raw responses, reference cards, timings, options, key and solver results. The sample [JSON Schema](docs/sample.schema.json) describes [JSON Lines](data/samples.jsonl), one worked example per line. Keys are zero-based and numeric values are strings to preserve exact fractions.

## Additional experiments

Open **Evaluation lab → New types → Try a new integer-answer brief**. Free-form starts with a problem brief alone. The local writer constructs the stem, choices and arithmetic. A separate call reads the stem. Inspect the calculated steps, estimated level and any disagreement. A reference-assisted mode is available separately. All custom experiments are staff-only and excluded from release. See [example request](docs/custom-request.json), [captured reference-assisted response](docs/custom-response.json) and [free-form failure](docs/Preview-failure.json).

~~~sh
curl --fail-with-body http://localhost:8765/api/transfer \
  -H 'Content-Type: application/json' -H 'X-Athena: desk' \
  --data-binary @docs/custom-request.json
~~~

## Original baseline and tests

The following table describes the original free-writing pipeline. The [first report](docs/Technical-report.pdf), [original samples](data/samples.json) and [original release demo](docs/AthenaPrep-Demo.mp4) are historical controls.

| Question | Measured result | What to inspect |
|---|---|---|
| How well did the writer perform? | 25 of 36 usable as written under an unblinded assistant audit. Mean explanation score 4.19/6. | [Audit](data/audit.json) and [raw responses](data/first) |
| Did validation catch the bad wording? | The original checks caught 7 of 11 issues and flagged 11 of 25 usable questions. Updated checks caught the other four on the same examples. | [Scorecard](data/scorecard.json) and [regressions](tests/test_domain.py) |
| Did difficulty match? | 21/25 agreement, macro F1 0.806. Eleven items were unrateable. | Select a confusion-matrix cell in the lab. |
| Were methods retrieved? | Reranking placed the expected card in the first three for 18/18 in-scope queries. Only 2/6 unrelated queries were declined. | [Development and held-out queries](data/retrieval.json) |
| Did retrieval help generation? | Hybrid gained one automated pass and lost one against no retrieval. Sixteen of 18 pairs tied. | [Paired records](data/paired) and [counts](data/comparisons.json) |
| Are common failures reproducible? | All 54 injected defects triggered their intended flags. All 18 clean controls passed. | [Controlled cases](data/challenge.json) |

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

Read [the engineering notes](docs/Architecture.md) for method boundaries, operating limits and a rollout checklist.
