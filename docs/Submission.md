# Reviewer guide

**Intended use** · A Python screening prototype for supervised CAT Quant authoring. The studio covers Motion, Mixtures and Percentages. Editorial discussion and a recorded human decision are part of the workflow. No study questions or experimental drafts are pre-approved.

[Report](AthenaPrep-Submission.pdf) · [Captioned screen recording](AthenaPrep-Submission.mp4) · [Quick start](../README.md) · [Architecture](Architecture.md)

## Assignment crosswalk

| Requested | Implementation | Evidence beyond the minimum |
|---|---|---|
| AI-generated Quant with difficulty variation | Choose a method, target or grid. Local Qwen chooses a scenario and generates a hint. Python renders the chosen facts, solves them and constructs distractors. | [Frozen generation requests](../data/inspection/protocol.json), [24 original first attempts](../data/inspection/items), [prompt and response for QA-S05](../data/inspection/items/04.json). Seven easy, nine medium and eight hard after the route rubric. |
| At least 20 generated questions with answers, options, explanations and structured output | [24-question PDF](AthenaPrep-24-Verified.pdf) and [instructor JSON](../data/inspection/instructor.json) | [Student JSON](../data/inspection/student.json) omits the key, hints and solution. Distractor feedback, alternative targets, numerical checks and revision evidence are separate. |
| Find wrong keys, ambiguity and duplicates | Parse the student copy, compare recovered constraints, check rational-equivalent choices and solve for uniqueness. Block numerical duplicates and flag nearby wording for review. | [Live two-route proof](Validation.png), [historical 252 mutations](../data/unseen/mutations.json), [paired 12-defect audit](../data/inspection/report.json). |
| Reference verification | Require a registered method card and current snapshot. Compare BM25, dense, hybrid and reranked matches. | [Historical retrieval](../data/retrieval.json), [new 30-query comparison](../data/scope/report.json), live reference explorer and [paired generation test](../data/comparisons.json). |
| Evaluate accuracy, explanation quality and difficulty | Blind calculations, exact keys, assistant grading, failed assignments retained, route labels and macro F1. | [48 development briefs](../data/atlas/report.json), [36 additional final briefs](../data/reserve/report.json), [diagnostic on two real past papers](Past-papers.md). |
| Human review | Review desk asks for an independent answer and difficulty, shows the reasoning and permits revision, rejection, approval or withdrawal. | [PostgreSQL integration tests](../tests/test_database.py) and [publication guards](../tests/test_certification.py) cover competing edits, stale digests, access roles, answer-free downloads and withdrawn releases. |
| Setup, limitations, dependencies, demo and test cases | [README](../README.md), [request example](batch.json), [OpenAPI](../web/openapi.json), [tests](../tests), [demo](AthenaPrep-Submission.mp4) | [Operational evidence](load/) includes reports of failed runs, gateway statistics, concurrent AI workloads and restart checks. |

## What changed and how to interpret it

The historical 36/36 covers keys on 18 methods with two targets each. It came with 32/36 acceptable explanations and 29/36 level matches. There were 9 usable drafts in the fifth 12-item blind trial. Reranking declined 2 of 6 unrelated queries. Adding retrieval made no net difference in 18 pairs. The 84 [worked examples](AthenaPrep-84-Solutions.pdf) include corrections and have no academic approval.

### Controlled release boundary

[Policy files](../data/inspection/policy.sha256) identify the checks and mutation definitions. The [24 answers](../data/inspection/answers.json) came from separate calculations before scoring. The exact same records and mutations went through the earlier and new policies. Passing means eligible for human review. The comparison excludes similar phrasing alone from hard failures.

| Check | Earlier | Current |
|---|---:|---:|
| Valid controls passed | 24/24 | 24/24 |
| Planted defects held | 8/12 | 12/12 |
| Incorrect keys among all passes | 0/28 | 0/24 |
| Altered worked calculation missed | 0/1 | 0/1 |
| Missing generation | 0/24 | 0/24 |

The added checks caught an exposed answer in a hint, a conflicting topic, contradictory choice feedback and an invalid wording fingerprint. The initial implementation already checked exact answers, Z3 witnesses and choice substitution. The new layer recovers facts from the final wording before substitution, recalculates a displayed equation, closes the legacy-reader fallback for release and rechecks snapshots at download. See [certification](../app/certify.py). Each known fault appears only once in this set. The test measures the specified failure modes, not the probability of every possible defect.

All 24 main worked calculations matched. **Some raw draft hints were wrong.** QA-S14 confused retained volume with final concentration, QA-S16 confused mass of sugar with mass of mixture, QA-S20 reversed a difference, and QA-S24 reversed the commission calculation. The leak detector cannot judge every semantic mistake. The [editorial prompts](../app/hints.py) replace all draft hints in the instructor samples. Original responses remain available. QA-S05 in this pack uses 216 km. The walkthrough uses a different, previously frozen item with a 378 km answer.

### Generalisation and explanations

Each open model invocation receives a problem brief without the expected answer, solution, expression or level. An author call writes the question, method, computation and distractors. A separate call to the same model reads the stem. These are correlated, not independent confirmation. The checker evaluates restricted arithmetic. Offline reference calculations and assistant review test whether that arithmetic actually answers the question.

| Set | Policy | Drafts | Correct key | Usable | Levels | Macro F1 | Explanation issues | Wrong among unflagged |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 48 development | Baseline | 38 | 36 | 26 | 29 | .673 | 5 | 0/29 |
| 48 development | First revision | 41 | 37 | 25 | 33 | .745 | 9 | 0/30 |
| 36 fresh | Baseline | 30 | 25 | 19 | 28 | .847 | 7 | 1/20 |
| 36 fresh | Final experiment | 32 | 25 | 19 | 29 | .852 | 8 | 2/21 |

[Development findings](../data/atlas/findings.json) exposed lost calculation detail. The [final policy](../app/checked_open.py) reconstructs enumeration bounds, sample matches and subtotals. The [last 36 inputs](../data/reserve/lock.json) include fresh problem structures, not 36 numerical variants of one template. They span broader mathematical reasoning, including topics such as symmetric matrices, outside a representative CAT syllabus. The release grammar does not cover these new briefs. Core operations may recur between sets. The two policies share the original calls, verified by trace prefix and file digests. Repairs consumed 13 extra calls on the fresh set. Each assigned request counts once. No question was replaced or retried after grading.

Usable requires a correct writer key, four distinct options, faithful wording, agreement with a unique reading, no unresolved flags and adequate working. Explanation issues count false or unsupported reasoning on returned drafts, including held items. They are not an independent teaching assessment. Scoring counts missing drafts as misses. Difficulty uses the shortest expected route. Easy is direct substitution or a definition. Medium links intermediate quantities. Hard requires cases, joint constraints or optimisation. The assistant pre-labelled each final brief. Agreement improved by one, while usability did not change. The 19 usable drafts split into 8 easy, 6 medium and 5 hard.

**Two shared wrong answers.** In [the logarithm problem](../data/reserve/revised/06.json), both calls gave 81. The requested exponent is 8 since 3⁸ = 6561. In [the committee problem](../data/reserve/revised/26.json), both gave 381. At least two members of each profession allow only (2,3) and (3,2), giving 10 × 20 + 10 × 15 = 350. Reversing the last arithmetic step proves neither interpretation. These records are held outside the question bank along with all other open drafts.

### Retrieval decision

The [new threshold](../data/scope/calibration.json) was calibrated on the older queries, charging twice the cost for false suggestions as for missed relevant notes. On 30 fresh queries, unrelated abstentions improved from 1/12 to 9/12, but top-three relevant hits fell from 17/18 to 13/18. Five relevant requests were declined. Keep the stricter rule in the optional reference explorer. Require exact skill provenance for controlled records. Do not allow retrieval to certify an arbitrary item.

### Operating and review policy

Use a dedicated local database. The model runs on the host. Docker Desktop uses a loopback connection pool. The raw port remains susceptible to the historical forwarding fault. See [workload commands](Release-checks.md), [scoring code](../scripts/score_atlas.py) and [the latest results](load/). The controlled stress workload generated 1,800 mathematical forms and checked all 7,200 options, malformed wording and corrupted steps. There were 1,528 unique form-and-value signatures. This exercises code paths independently of the AI author.

A reviewer should solve first, grade correctness, completeness and clarity separately from 0 to 2, and compare the assigned level with their own. Require full correctness and at least 5/6. Evidence can be inspected without approving. Revise or reject any uncertain statement. Require another academic reviewer for material disputes as an operating recommendation. The application does not enforce two-person sign-off. Before real public service, add individual authentication, TLS, quotas, tested backups, teacher calibration and student-response analysis.

Do not spend the next cycle on more templates or fine-tuning. First collect blinded teacher labels for multi-stage quantities, evaluate falsified assumptions as well as numerical keys, and freeze another external set. Gains should include coverage and error rates among accepted items. Repeated sampling on known failures is regression testing only.

## Larger batches and the current decision

* The [first 48-slot load run](../data/hard/first.json) exhausted six commission slots. The [expanded inventory](../data/hard/stock.json) covers 4,066 sets of givens, 8,132 targets and 32,528 displayed choices. A [second 48-slot run](../data/hard/report.json) completed in 340.75 seconds. All 48 keys matched and 46 drafts reached review. See [concurrent load](load/hard-concurrent.json).
* The [Hard queue](../data/qualification/report.json) received 40 requests per topic over three batches with two workers. A separate solver recomputed all 120 final keys successfully. Of 152 attempts, 37 had similar wording and one was a duplicate. The original 99 clean drafts rose to 114 after bounded redraws. Six similar commission questions stayed held. **The 119-clear requirement failed.** Suggestions for a less frequent retail context now run before authoring. No gain is claimed without a future independent run.
* [Six CAT-style forms](Past-papers.md) use distinct numerical proposals, a pinned server model, a closed grammar and exact substitutions. The first 120 all matched and rejected 480 edits. The [follow-up protocol](../data/confirm/protocol.json) excludes those 120 numerical signatures. It adds two mutations per draft targeting explanation copy and quantities. [Complete follow-up data](../data/confirm/report.json) and [offline verifier](../scripts/confirm_challenge.py) are separate from the earlier open diagnostic. These ratings have no academic sign-off.
* The [first open revision](../data/field/regression.json) recognises a limited set of mathematical statements in both the brief and the output. It improved proposed keys on the previous 36 from 25 to 29, catching both previously unflagged wrong answers. All corrected drafts remain held. The prior blind usability result is still 19/36. On [eight more briefs](../data/field/diagnostic.json), a smaller 4B writer produced seven drafts and five correct keys. One of three unflagged keys was wrong. This is a small exploratory diagnostic with different hardware load and model size.
* Both readings counted multiples of three to solve a constrained staircase problem. The correct method places two-step moves in separate gaps among one-step moves. With zero, one, two or three long moves there are respectively 1, 7, 10 and 1 arrangements, totalling 19. A new recurrence independently checks that result. A digit counter checks decimal place contributions, and a painted-cube check reconstructs boundary positions. [Development replay](../data/field/followup.json) now gives seven correct keys and zero wrong among two unflagged results. The triangle draft is still missing. Correct keys alone do not establish explanation quality or human usability.

The [70-second recording](https://athenaprep-quant.vercel.app/review.html#demo) follows a new challenge through all eight studio pages. The public site serves controlled generation and a reproducible evidence snapshot. Its review decisions and releases are demonstrations scoped to a browser tab. Free-form writing, the hybrid index, fresh solver checks and persistent decisions run in the local Python workspace.
