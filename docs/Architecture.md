# From a quantitative brief to a release

## Release boundary

[certify.py](../app/certify.py) applies the editorial audit and then recovers a method, givens and target from the final stem. Each printed option is converted to its stated unit and substituted in a separate constraint. Z3 checks uniqueness for the base quantity. The displayed calculation is independently parsed and the intermediate or final quantity tested by substitution. The verifier also checks the registered note, option feedback, answer leakage pattern, topic and wording digest. An unrecognised legacy paraphrase cannot pass on a reader vote. Uniqueness of arbitrary natural-language interpretations is outside scope.

The [worker](../app/jobs.py) validates in a transaction against the active bank. [Approval](../app/main.py) repeats the checks against current revisions. Release and download recheck the approved collection and its digests. Student endpoints return only the student copy. Rejection and withdrawal keep the underlying revisions. A similar phrasing alert is reviewable. A duplicate problem blocks release.

The [reference explorer](../app/reference.py) gates suggestions with the held-out [scope study](../data/scope/report.json). The constrained author still requires the registered note for its method, including a visible pin if ranking misses it. An arbitrary open draft cannot pass via reference similarity.

The [open experimental path](../app/checked_open.py) calls the original prompt pipeline, [recovers checkable intermediate arithmetic](../app/refinery.py) and renders bounded searches from executed cases. Conflicts remain visible. The open endpoint has no insert or approval action.

## Authoring and evaluation history

The queue fixes the requested topic and level, then optionally fixes a skill and target. The grid encodes the requested distribution. The displayed estimate can change after the shortest solution is assessed. See [the two targets for each method](../app/lessons.py) and [the route assessments](../app/editorial.py). These assessments were calibrated on known material. They remain editorial estimates until a learner study is available.

The [controlled writer](../app/author.py) constructs three admissible briefs, removes known parameter collisions and asks local Qwen to select a context, name, numerical brief and hint. It renders the factual clauses using the selected values. The second call gets only the facts and target. It selects the supporting sentence and rates sufficiency and difficulty. A selected sentence guarantees a literal quote. It does not establish that the model chose the strongest evidence.

The parser reconstructs the method, numbers and target from the displayed text. Z3 checks the base unknown, then a deterministic transformation maps that value to the target. A second conservation equation is applied to every displayed option. Changes outside the grammar are held. A missing equal-distance constraint has a dedicated counterexample search. Most other omissions receive an unsupported-wording hold. Steps are regenerated for comparison and a reverse numerical check is added. A shared rule error can affect both construction and validation. The separate solution file, regression tests and final human review limit this risk.

The [free-form writer and reader](../app/open_math.py) operate separately from the editorial queue. Only a plain brief is passed to the writer. The reader receives the generated stem. Both make local, schema-constrained calls. The [exact calculator](../app/calculator.py) walks an allowlist of arithmetic nodes with rational operands, limits on computation and bounded integer outputs. It reconstructs intermediate steps, examples of matching cases and extremal witnesses. It does not execute generated Python. A conflicting reader now creates a permanent warning on that preview even if the follow-up repeats one answer. [Pair-count bounds](../app/count_bounds.py) reject impossible totals for recognised conditions. Human review is still necessary. Free-form generation defaults to two active previews per process with four waiting positions. See [trials and operating limits](Release-checks.md).

The [earlier workbench](../app/transfer.py) is retained for reproduction. [Reference-assisted trials](../app/guided.py) receive the supplied integer key. Three model-proposed alternatives are filtered with an authored reserve list. The input solution is preserved. The model estimates difficulty from the finished question. Staff must check the reference and alignment manually. [Case calculations](../scripts/oracles.py) apply to the frozen benchmark inputs only. No model-produced code runs. Neither preview path can publish content.

The [practice API](../app/lab.py) returns a projection without solutions and scores selections on the server. The timer and answers survive tab navigation via session storage. Practice is for reviewers. A staff account can also open the full evaluation material. Only approved release endpoints are intended for student use.

## Shared architecture and original baseline

~~~mermaid
flowchart LR
  UI[Review desk] --> API[FastAPI]
  API <--> DB[(PostgreSQL)]
  DB --> Worker[Worker]
  Worker --> Rule[One of 18 methods]
  Rule --> Retrieval[Three retrieved cards]
  Retrieval --> Writer[Local writer]
  Writer --> Reader[Stem-only reader]
  Rule --> Exact[Fractions and distractors]
  Reader --> Proof[Z3 uniqueness]
  Proof --> Checks[Agreement, evidence and similarity]
  Exact --> Checks
  Checks --> DB
  API --> Review[Human decision]
  Review --> Release[Revision manifest]
~~~

1. **Construction.** [domain.py](../app/domain.py) defines a closed vocabulary of methods with explicit units, admissible parameter construction and a reasoning target. Two methods occupy each topic and difficulty cell. The worker randomizes their order within a batch. A numeric seed and selected rule travel with the draft. Some method combinations have a small finite domain. Repeated runs may surface duplicates.
2. **References.** [search.py](../app/search.py) ingests original method notes using LlamaIndex. Each card carries a stable ID, method, common mistake and reading link. The card metadata and model revisions determine a new collection name when inputs change. Restart both processes and run setup after modifying the corpus. Local embeddings use ONNX and the BGE CLS vector with unit normalization. Exact FAISS search supplies the dense baseline. Chroma stores the persistent collection. Hybrid uses reciprocal rank fusion with a constant of 20 on zero-based ranks. Rerank scores the first eight with MiniLM and returns three. The development threshold in the benchmark tests abstention. Generation accepts only in-domain briefs and checks the intended reference explicitly.
3. **Inference.** [engine.py](../app/engine.py) uses LangChain Core prompts and the OpenAI Python SDK against local Ollama. In the original baseline the writer recasts the numerical problem and offers a hint. The reader receives only the resulting stem and the method catalog. Pydantic validates schema-constrained JSON. Each call records the prompt and hash, response, duration and token count. The trace includes the model digest. The optional hosted call path is disabled, is outside the batch selector and has no live benchmark here.
4. **Agreement.** Exact fractions produce the answer independently of model prose. Common-error arithmetic supplies candidate distractors, with proportional fallbacks when values collide. Four unique numerical choices are shuffled with the key. The validator checks the method, ordered digits, literal support and selected wording conditions, and normalizes compatible units and equivalent fractions. A second, separately encoded constraint system asks Z3 for a different positive target. The controlled grammar supports deterministic rechecking of canonical edits. The reader can misclassify a valid sentence. The absence of a second solution applies only to the recovered constraints.
5. **Editorial control.** [jobs.py](../app/jobs.py) serializes duplicate checks against the active bank. Equal normalized stems or equal rule and arguments trigger a duplicate flag. An exact nearest-neighbour vector search identifies likely paraphrases. At 0.985 cosine similarity a reviewer may resolve a wording warning explicitly. Other flags prevent approval. A single automatic repair retains the arguments and produces a fresh revision. Every manual edit is also rechecked. Formula steps are compared with trusted templates. Hints are excluded from releases.
6. **Delivery.** [main.py](../app/main.py) locks the current item for decisions, checks the submitted revision and SHA-256 digest, and revalidates on approval. Approval requires a correct answer, complete grades with correctness 2 and at least 5/6 overall, plus a note. The reviewer sees the proposed answer after solving or choosing to inspect. The interface hides the key during the initial solve. Editorial clients receive the complete record, so this is a workflow aid, not a secure examination environment. A manifest binds IDs, revisions and digests. Downloads check current status and withdrawals. Student fields are allowlisted on the server.
7. **Client.** React, TypeScript, Vite, Tailwind, Radix Dialog, TanStack Query and Table, KaTeX and GSAP. The sky and architecture are original local SVG geometry. Pointer motion decays to rest and reduced motion disables the animated paths. The optional night theme is stored locally. Fonts and client assets are served locally. Click charts to filter live records. Counts in the evaluation lab always describe the saved benchmark.

## Source register

| Card IDs | What the original notes cover | Reference for the underlying principle |
|---|---|---|
| QA-01 to QA-06 | Elapsed time, relative speed, return journeys, delays and averages | [OpenStax Elementary Algebra 2e, uniform motion](https://openstax.org/books/elementary-algebra-2e/pages/3-5-solve-uniform-motion-applications) |
| QA-07 to QA-12 | Mass balance, ratios, dilution and replacement | [OpenStax, mixture applications](https://openstax.org/books/elementary-algebra-2e/pages/5-5-solve-mixture-applications-with-systems-of-equations) |
| QA-13 to QA-18 | Percentages, discounts, profit and changing bases | [OpenStax, percent applications](https://openstax.org/books/elementary-algebra-2e/pages/3-2-solve-percent-applications) |

[Card catalog](cards.json) · [BGE](https://huggingface.co/BAAI/bge-small-en-v1.5) · [MiniLM](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2) · [Qwen3.5 4B GGUF](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF) · [9B GGUF](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF)

The corpus contains 18 authored summaries. The links identify related textbook sections. They are not verbatim source passages or evidence that a particular item matches official exam difficulty. Exam stems are excluded. Originality checks cover the active bank only. [Model import](../scripts/prepare_model.py) and [retrieval model setup](../app/search.py) contain SHA-256 expectations. Refer to each provider for its weight terms.

## Reproduction and limits

The original data directory is the record of the experiment. The two model trials each used nine matching tasks. The pilot directory is excluded. The 36 first attempts and 18 pairs used 4B. The reference comparison measures the original automated gate. The same mathematical templates feed the paired runs, and the academic audit was unblinded. These small, related cases cannot establish generalization. The 72 validation fixtures are deliberate single-fault transformations. Numerical challenge success cannot stand in for arbitrary prose review.

For fresh inference, use the studio. To repeat the batch experiments separately, run `uv run --frozen python -m scripts.generate athena:4b trial` and `uv run --frozen python -m scripts.generate athena:4b full` in a separate working copy with fresh trial, first and paired output directories. The script reuses existing files by design. Do not reuse the included wording corrections or audit labels on new outputs. Store new labels independently. New inference can differ across Ollama builds and hardware.

## Failure and operating boundaries

* Database row locks, unique slot IDs, an idempotency key and a 12-minute lease protect commits. An expired job can be claimed again. Each retry must present the current attempt and lease. A stop or crash can still repeat inference. There is no exactly-once guarantee for the local model call. A slot gets at most three claims per budget. Malformed input and offline models can fail early.
* An unavailable model or failed free-form extraction leaves the previous revision intact. Check the worker, model inventory, PostgreSQL connection and retrieval checksums before resuming. After rule changes run `uv run --frozen python -m scripts.recheck` on a backup or staging copy first. This creates new revisions for pending items whose flags changed.
* Use human reviewers for realism, alternative interpretations, shortcut difficulty, explanation completeness and distractor quality. The product uses role keys, not individual identities. Before wider use, add per-user authentication, independent review assignments, transport protection, rate limits, telemetry and a retention policy for prompts. Test backup recovery, longer load profiles and multiple workers. See [measured local profiles](load/). The exact duplicate scan and full-bank desk response target a small editorial team.
* Recheck difficulty against independent student performance. Compare response time, accuracy and discrimination on enough unseen questions before changing the rubric. Collect independent reviewer agreement and an untouched external test set before claiming academic readiness.

## Current authoring and review boundaries

Live mixed batches persist the exact method and target for each slot. The route rubric applies before generation. An explicit method request uses the original catalogue address and can be reclassified. For methods 2, 10, 16 and 17 the scheduler supplies one unused fixed numerical brief. Other methods normally supply three. In a collision only, the worker can try two further briefs, recording the originals. A failed mathematical proof does not earn a redraw. The retail planner now suggests less frequent merchandise and checks prospective wording against bank embeddings. The actual draft still faces the unchanged duplicate threshold.

The isolated [reviewer entry point](../site/api/challenge.py) can serve the interactive evidence with a narrow generation API. Its server loads a pinned quantised [SmolLM2 checkpoint](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/blob/main/onnx/model_quantized.onnx) with ONNX Runtime and checks the model and tokenizer SHA-256 digests. It processes an integer method identifier, never arbitrary prompts, database commands or credentials. A process permits one concurrent calculation, 24 attempts per minute, and remembers 256 recent signatures. These limits are per instance. Multiple independent instances would require shared limits and persistent deduplication. The static version shows recorded results and hides generation when the service is absent.

Free-form trials retain the original model reasoning. The [additional arithmetic layer](../app/open_guard.py) first matches both the input and rendered text. It checks integral powers, variance, constrained divisor counts, committee selection, grid paths, restricted step sequences, digit counts or painted cubes when both statements can be interpreted. A mismatched reading is flagged. A corrected calculation preserves the original and remains under review. Unrecognised text shows a manual-check warning. No open trial can be approved or included in a release.

The public service and static site have no workspace keys, editorial decisions or student data. Credentials and models are excluded from the source archive. Only the workstation has the Qwen pipeline, PostgreSQL workflow and reviewer actions. Running it on another network requires authentication, traffic limits, operational monitoring and tested backups.
