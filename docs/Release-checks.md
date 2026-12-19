# Earlier verification and deployment measurements

For the current comparison see the [submission report](AthenaPrep-Submission.pdf) and [reviewer guide](Submission.md). These historical cohorts remain unchanged.

[Overview](Overview.png) · [Motion demo](AthenaPrep-Motion.mp4) · [Assignment checklist](Verification.md) · [Architecture](Architecture.md) · [Worked questions](../data/study.json)

**Release decision** — suitable for supervised editorial work on a trusted machine. Free-form drafts are experiments. Their output has no direct path into a student release. The 84 worked practice items and 72 starting editorial records are separate from these experiments. No academic reviewer has approved the seed material.

## What did the model know?

A test author supplied plain mathematical briefs with the facts and target quantity. The model received no target key, worked solution, expected expression or difficulty label for those briefs. A generic example illustrates the output format. The writer creates the wording, method, calculation and distractors. A second invocation of the same local Qwen 9B model sees only the student wording plus instructions. These calls can make correlated mistakes. Exact arithmetic establishes the result of an expression, while the relevance of that expression to the question is a separate issue.

The five new trials contain 96 distinct briefs beyond the original 18-method generator. They include new forms such as tree invariants, monotone digits, finite tariff comparisons, harmonic means, constrained products and triangle partitions. Some operations and underlying skills recur. The versions changed between trials. Treat the rows as successive engineering experiments, never one uniform accuracy estimate. The earlier 8/24 result used a different approach.

| Run | Assigned | Drafts | Correct keys | Usable | Usable in two calls | Level matches | Macro F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Pilot](../data/blind/report.json) | 24 | 21 | 19 | 0 | 0 | 11 | .409 |
| [Second](../data/prospective/report.json) | 24 | 18 | 17 | 16 | 14 | 16 | .735 |
| [Third](../data/extended/report.json) | 24 | 22 | 20 | 17 | 15 | 17 | .735 |
| [Fourth](../data/holdback/report.json) | 12 | 11 | 11 | 11 | 10 | 10 | .868 |
| [Fifth](../data/frontier/report.json) | 12 | 11 | 9 | 9 | 8 | 11 | .952 |

A usable question has a matching key and reader answer, four distinct options, preserved conditions, adequate reasoning under an assistant review and no unresolved flags. Difficulty is scored separately against a precommitted shortest-route rubric, including every missing item as a miss. The rubric and editorial judgements have no independent teacher calibration. The first pilot over-rejected clear questions when the reader reported insufficient information. The later reader describes the missing condition explicitly. In run three, three explanations contradicted otherwise correct arithmetic. The [specific findings](../data/extended/findings.json) remain in the denominator.

The last two sets together produced 20 usable questions and 21 difficulty matches in 24 assignments. Eighteen were usable with exactly two model calls. Twenty-two returned a draft. Two correct difficulty labels belong to incorrect answers on the last test. Each set had four assignments per nominal level. This small sample cannot establish a service guarantee.

## What failed in the fifth run?

- [Joined tiles](../data/frontier/06.json) failed closed. The reader returned several assignments instead of one supported calculation. Seven tiles of side 9 cm give a 63 by 9 rectangle, with perimeter 144 cm.
- [Triangle partitions](../data/frontier/10.json) produced a correct writer count of four. Two reader calls returned eight by admitting equality at the boundary. The live rule now retains the writer and flags every disagreement. The possible triples are (3,8,9), (4,7,9), (5,6,9) and (5,7,8).
- [Card pairs](../data/frontier/11.json) received 66 from both passes. An odd sum requires an odd gap. For gaps 5, 7, 9, 11, 13 and 15 the counts are 11, 9, 7, 5, 3 and 1, totalling 36. A [separate bound](../app/count_bounds.py) now flags impossible answers for recognised ranges, parity and gap conditions. Passing the bound alone proves nothing about the key.

The [two live post-fix replays](load/recheck-pairs.json) used the same briefs on the rebuilt server. The triangle question produced 4, 8 and 8. The writer’s 4 was preserved and the conflict was flagged. The card question produced 52, 66 and 36. The conflict and the upper bound both flagged it. The proposed 52 was still wrong. These are regression checks on known failures. The fifth score remains unchanged. A larger external test is still needed. The [exact interpreter](../app/calculator.py) supports bounded integer answers, signed numbers, rational intermediate values, finite searches and a single linear unknown. It rejects unsupported constructs and lossy decimal literals. It never calls eval or executes generated Python. Some proofs still include calculator syntax. The supported, publication-oriented workflow has [separate worked solutions](AthenaPrep-84-Solutions.pdf) and checks.

## Inspect and reproduce

In **Evaluation lab → New types**, click any of the nine trial cards, filter the confusion matrix, and compare the author with the separate calculation. The [brief list](../data/frontier/briefs.json), [levels](../data/frontier/levels.json), [manifest](../data/frontier/manifest.json), per-item prompts and responses, [review notes](../data/frontier/findings.json) and [offline scoring code](../scripts/blind_score.py) are included. Each archived source file is checked against its manifest. Each trial counts every assignment, including rejected generations. Up to two calls per stage are allowed for invalid output. Disagreement can trigger a third solve. Generation settings and raw records are preserved because GPU sampling may vary.

Run `make setup`, `make test`, `make browser` and `make evaluate` in a dedicated PostgreSQL database. The last target recomputes results from captured records. For a fresh trial, create new briefs.json and levels.json in a new directory, freeze those inputs and use `uv run --frozen python -m scripts.blind INPUT OUTPUT` with a new output path and local 9B installed. Independently calculate and assess those new questions. The included references apply only to the captured briefs.

## Reproducing the load

Use an isolated database. These commands create real batches. Start host Ollama with `OLLAMA_NUM_PARALLEL=2` set on the daemon and both local models installed. Export the following in each terminal. Use separate ports if the desk is running.

~~~sh
export COMPOSE_PROJECT_NAME=athenatest
export ATHENA_PORT=18767 ATHENA_PG_PORT=55490 ATHENA_PUBLIC_PORT=18768
export ATHENA_WORKERS=2 ATHENA_PREVIEW_LANES=2
make docker
~~~

In another terminal with the same exports, use a fresh output directory.

~~~sh
dest=$(mktemp -d)
curl -fsS http://localhost:18768/health/ready
curl -fsS http://localhost:18768/api/models
uv run --frozen python -m scripts.ai_load 18768 preview "$dest/open.json"
uv run --frozen python -m scripts.ai_load 18768 queue "$dest/batch.json" --model athena:4b
LOAD_KEEPALIVE=20 uv run --frozen python -m scripts.load_check 18768 "$dest/http.json" --sustain
~~~

The 9B workload submits four different briefs concurrently and verifies the returned keys against separately calculated answers. The 4B workload submits eight distinct jobs, each using retrieval, authoring, reading, solver checks and persistence. The load client does not retry requests. The two workloads run in sequence. The latency includes queue time. The AI workloads are short bursts on one machine. The dashboard displays the first two recorded runs. Saved slot events come from an isolated model server. `scripts/slot_events.py` extracts sampler starts and releases between two log-line offsets, and `scripts/operations.py` builds the timeline. No raw host logs are needed to use the dashboard.

## Recorded model traffic

| Run | 9B previews | Time | p95 | 4B jobs | Time | p95 |
|---|---:|---:|---:|---:|---:|---:|
| First | [4/4](load/concurrent-open.json) | 38.66 s | 38.59 s | [8/8](load/concurrent-queue.json) | 47.26 s | 47.18 s |
| Repeat | [4/4](load/repeat-concurrent-open.json) | 42.81 s | 42.31 s | [8/8](load/repeat-concurrent-queue.json) | 71.22 s | 71.00 s |
| Third | [4/4](load/release-concurrent-open.json) | 49.59 s | 49.08 s | [8/8](load/release-concurrent-queue.json) | 76.59 s | 76.44 s |

Each round contained eight preview calls and sixteen queue calls. The [preview trace](load/release-open-slots.json) and [batch trace](load/release-batch-slots.json) confirm a peak of two simultaneous inference slots. The three rounds used the same workload shapes for comparability, not as a new quality benchmark. Other builds and checks shared the machine, so timing differences cannot be attributed to the code alone. Sample sizes make p95 close to the maximum. All 24 queue records had exactly one attempt and survived [another redeployment](load/verified-restart-24.json) with matching digests and slot IDs.

The initial interaction with the validation bench took 5.35 seconds during a traced cold start, exceeding a five-second browser assertion. Index preparation now completes before the server reports readiness. Two independent browser starts measured about 140 and 80 ms for the same request. [Container timing and both witnesses](load/warm-start.json) were checked after rebuilding. This moves cold-start work to deployment. It does not remove startup cost.

## Connection stability

Docker Desktop previously returned [20,764 errors](load/reproduction.json) during a 24-client test with 20 idle connections. The failure was intermittent. A [later direct run](load/port-before.json) passed. The new [loopback gateway](../scripts/docker-gateway.mjs) bounds the upstream socket pool at 20 and never replays a write. The underlying VM forwarding problem has not been isolated. Use the gateway for the tested path. The raw Compose port bypasses this protection.

| One-minute mixed HTTP run | Requests | Errors | p95 | Client connections opened | New upstream connections |
|---|---:|---:|---:|---:|---:|
| [First](load/bridge-one.json) | 10,583 | 0 | 282.5 ms | 10,502 | 20 |
| [Repeat](load/bridge-two.json) | 11,061 | 0 | 282.6 ms | 11,027 | 19 |

The same 24-client and 20-idle configuration was used. These requests read the desk, evaluation, samples and item details, run validation and score practice. AI requests are counted separately. Gateway deltas include one preflight and ten warmups per run. The three prior upstream errors in the cumulative snapshots predate these measurements. Compare [before and after](load/bridge-one.gateway.jsonl) and [the repeat](load/bridge-two.gateway.jsonl).

The local regression suite contains 167 passing tests. Browser checks cover all eight pages, desktop, tablet, phone and reduced motion.

The default desk trusts local users. Keep the ports on loopback. A public deployment needs personal identity, access controls and audit ownership, TLS, traffic quotas, backup restoration drills, and independent academic review. No hosted model fee, paid API key or new third-party add-on is required.
