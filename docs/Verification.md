# Assignment coverage and verification

[Current submission and comparison](Submission.md) · [24 generated examples](AthenaPrep-24-Verified.pdf) · [Captioned walkthrough](AthenaPrep-Submission.mp4)

[Earlier evidence and instructions](Release-checks.md) cover the additional 96 assignments, Docker connection pooling and parallel model tests. The original controlled results and earlier transport measurements below remain available for comparison.

**Scope** · CAT Quantitative Aptitude, four-option integer or exact-rational questions. Original educational material, synthetic business names and situations, local inference. No candidate or student records. Scores are engineering measurements and assistant assessments. No human academic sign-off has occurred.

| Requested output | How to inspect | Supporting evidence |
|---|---|---|
| AI authoring at multiple difficulties | Generation studio → choose a method, target, retrieval mode and quantity | [Example batch](batch.json), [model trace](../data/unseen/19.json), [worker](../app/jobs.py) |
| Options, answer and reasoning | Open a draft, solve blind and reveal. Inspect the method, substitution and distractor notes | [84 worked records](../data/study.json), [solutions PDF](AthenaPrep-84-Solutions.pdf) |
| Wrong key, ambiguity and duplicate detection | Validation bench → select a defect, then test a custom edit | [252 exact reasons](../data/unseen/mutations.json), [earlier controls](../data/challenge.json) |
| Reference verification | Evaluation lab → Retrieval, then inspect a draft's evidence | [Source register](Architecture.md), [held-out queries](../data/retrieval.json), [18 notes](cards.json) |
| Test questions and structured output | Evaluation lab → Worked bank → filter and download | [Study JSON](../data/study.json), [original JSON Lines](../data/samples.jsonl), [sample schema](sample.schema.json), [OpenAPI](../web/openapi.json) |
| Accuracy, explanations, difficulty and errors | Fresh test, New types and Original audit include failed attempts | [Original assessment](../data/audit.json), [36 controlled](../data/unseen/report.json), [new methods](../data/transfer/report.json) |
| Human review recommendation | Review desk → reveal, grade, revise or hold. Releases → create revision-specific snapshot | [Decision code](../app/main.py), [integration tests](../tests/test_database.py), [original review demo](AthenaPrep-Demo.mp4) |
| Architecture, tradeoffs and demo | Start with the README and final report | [Final report](AthenaPrep-Final-Report.pdf), [new demo](AthenaPrep-Studio.mp4), [engineering notes](Architecture.md) |

## Interpretation and reconstruction

- The 36 controlled cases include the same 18 methods with two targets each. Numerical signatures are excluded against prior runs, including a development round retained in `data/round_b`. The manifest fixes task order, seeds, model digest, code hashes and reference snapshot. The student file omits keys. The assistant solved it before viewing the generated answers and graded worked steps afterwards. It had seen the question grammar. These are related observations.
- The original 69.4% was question usability under a different review protocol. The new 36/36 measures key agreement and solvability in the supported grammar. Explanation quality was graded separately on three 0–2 criteria. Correctness must be 2 and the sum at least 5. First-pass mean 5.64/6 with 32 meeting that rule. Two articles and a time-unit agreement error were also observed. The study edition includes revised reasoning and a numerical back-check.
- Difficulty follows the shortest viable route. Direct application is Easy, linked intermediate results are Medium, and interacting constraints, unknown baselines or necessary cases are Hard. The original assignment labels matched 29/36. After inspecting these cases, the revised route table reproduces 36/36 of those labels. This is a calibration fit. It cannot measure generalisation. The separate stem reader matched 19/24 across the two fresh 12-item reference-assisted groups, including 8/12 in the final group. No learner outcomes are available.
- The new-method tests use authored briefs, with some broader mathematical operations shared between them. Free-form received only the brief. It produced 13 complete records, 8 usable. The 4B guided arm received a checked integer key and a prepared derivation was attached after inference. Of 24 repeat briefs, 8 passed before editorial changes. Six of 12 further briefs passed. The final prospective group used an option guard with authored reserves. Ten of 12 passed. Two altered constraints escaped the numerical checks and were caught by reading the wording. These arms differ in model, supplied inputs and question types.
- After the tests, explicit [edits](../data/guided/editorial.json) and [reserve choices](../data/guided/alternates.json) support practice. Among the 48 new-method examples, 20 earlier collisions were repaired and 13 stems were changed, including typesetting. The final 12 had five collisions removed during generation. [Reference checks](../scripts/oracles.py) and [final checks](../scripts/final_types.py) recompute numerical results for these particular briefs. They do not validate arbitrary English.
- To reproduce recorded evaluations, use `make evaluate` after setup. To generate additional independent runs choose four new directories and run `uv run --frozen python -m scripts.holdout DIR`, `scripts.transfer DIR`, `scripts.guided DIR` and `scripts.final_types DIR` with the same Python invocation. The last three replay locked briefs. Write genuinely new briefs, references and checks before testing new methods. Never transfer grades to newly generated wording.

## Earlier operations and recovery

The isolated Compose stack used PostgreSQL 17 and a host Ollama runtime on macOS ARM64. To rerun on a disposable instance with a live 4B model, use the following commands. The write test creates one real batch. The sustained test sends requests for 60 seconds.

~~~sh
export ATHENA_PORT=18765 ATHENA_PG_PORT=55489
docker compose -p quantcheck up -d --build
curl -fsS http://localhost:18765/health/ready
curl -fsS http://localhost:18765/api/models
uv run --frozen python -m scripts.load_check 18765 /tmp/read.json
uv run --frozen python -m scripts.load_check 18765 /tmp/mixed.json --with-writes
uv run --frozen python -m scripts.load_check 18765 /tmp/sustain.json --sustain
docker compose -p quantcheck restart web worker
docker compose -p quantcheck down
~~~

Readiness checks the schema, UI and saved evidence. Inference availability is separate. Set `ATHENA_DOCKER_OLLAMA` for a non-default host port. The benchmark validates decoded responses, including an expected fault and a practice score. Traffic cycles through 30% desk, 10% baseline evaluation, 10% samples, 10% validation, 10% scoring and 30% details. The read-only run uses details for the two POST paths. Warm-up requests are excluded. Latency is end-to-end on one machine.

- [Shipping run](load/shipping.json) and [sustained profile](load/shipping-sustained.json) include 780 mixed requests and 17,123 further requests respectively, with zero failures. At 24 clients the short mixed p95 was 491.7 ms and the 60-second p95 was 161.4 ms. Peak sustained latency reached 1.41 s. These are different samples.
- Sixteen concurrent identical submissions produced one batch and one stored item. All 230 additional requests during generation passed. [The same digest survived restart](load/persistence.json). [Worker recovery](Recovery.txt) was separately tested by terminating a claimed worker and expiring its lease in an isolated schema. Inference may be repeated after a crash.
- The [first sustained run](load/first-sustained.json) failed 5,738 requests. A [repeat](load/reproduction.json) with 20 reusable connections for 24 clients recorded 18,767 protocol disconnects and 1,997 read errors via the host port. [Inside Docker](load/inside.json), the smaller pool completed 15,670 requests without failure. The host test with a 24-connection pool also passed. The evidence points to churn across the published port. The exact transport cause remains unresolved. A deployment must test its own proxy, connection policies and traffic mix. These early runs did not measure model concurrency. See [the later inference tests](Release-checks.md).
- The public-network release gate remains closed. Require authenticated individual users, access logs, TLS, quotas, backup and restore drills, timeouts at the proxy, multi-worker tests, an external question set and independent teacher calibration before wider use. For local use, restrict network exposure to loopback. Role keys are for trusted reviewers. No paid API or hosted service is required.
