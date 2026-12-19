[![AthenaPrep · CAT Quant Question Studio · AI Engineer prototype](docs/Studio.svg)](https://athenaprep-quant.vercel.app/)

<div align="center">

**[Open the studio](https://athenaprep-quant.vercel.app/)** &nbsp; · &nbsp; **[Generate a question](https://athenaprep-quant.vercel.app/#challenge)** &nbsp; · &nbsp; **[Test the validator](https://athenaprep-quant.vercel.app/#check)** &nbsp; · &nbsp; **[Watch the 70-second demo](https://athenaprep-quant.vercel.app/review.html#demo)** &nbsp; · &nbsp; **[Read the report](https://athenaprep-quant.vercel.app/AthenaPrep-Submission.pdf)**

[![Automated checks](https://github.com/akashjadon04/athenaprep-quant/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/akashjadon04/athenaprep-quant/actions/workflows/check.yml) &nbsp; [24 worked questions](docs/AthenaPrep-24-Verified.pdf) · [Assessment guide](docs/Submission.md) · [Setup](docs/Setup.md)

</div>

# Can a reviewer trust an AI-generated question?

This **CAT Quant prototype** drafts practice problems, checks the wording students actually see and gives an academic reviewer the evidence to approve, revise or reject each item. It covers motion, mixtures and percentages.

**Start with the [eight-page studio](https://athenaprep-quant.vercel.app/).** Open [CAT challenge](https://athenaprep-quant.vercel.app/#challenge), choose one of six methods and click **Generate live**. Answer the question to reveal the worked solution and see which choices fit. Expand **How this question was written** to inspect the model decision. No sign-in, installation, API key or model download is required.

> **Scope of the evidence** · The original [36/36 correct keys](data/unseen/report.json) came from supported forms. Only [9/12 unfamiliar drafts](data/frontier/report.json) were usable in a later trial. The original reranker declined [2/6 unrelated queries](data/retrieval.json), and [paired retrieval](data/comparisons.json) gained one pass and lost one. The 84 practice items are curated and await academic review.

## Take a question from draft to release

[![The public studio showing the review queue, validation shortcuts and difficulty mix](docs/Overview.png)](https://athenaprep-quant.vercel.app/)

| In the [70-second walkthrough](https://athenaprep-quant.vercel.app/review.html#demo) | Try the same action |
|---|---|
| 00:00 · Open the [dashboard](https://athenaprep-quant.vercel.app/) | Switch chart views. Compare 39 reviewable drafts with 33 flagged items in the initial bank. |
| 00:05 · [Generate](https://athenaprep-quant.vercel.app/#challenge) | Pick a method, use **Generate live** and choose **Review draft**. To test a blind solve, skip the answer reveal. |
| 00:15 · [Review](https://athenaprep-quant.vercel.app/#review) | Select the new draft, answer it, assign a difficulty, then grade the explanation and add a note. The filmed decision illustrates the controls. |
| 00:22 · [Inspect the bank](https://athenaprep-quant.vercel.app/#bank) and [export](https://athenaprep-quant.vercel.app/#releases) | Filter by **Live drafts**, snapshot an approved revision and compare student and instructor JSON. Withdraw the decision to block new downloads. |
| 00:28 · [Challenge the validator](https://athenaprep-quant.vercel.app/#check) | Try **Original**, **Wrong key** and **Missing condition**. Replay the routes below or jump to either stop. |
| 00:52 · [Evaluate](https://athenaprep-quant.vercel.app/#evaluation) | Check the paired audit, retrieval trade-offs, unfamiliar briefs and failed past-paper adaptations. |
| 01:02 · [Practise](https://athenaprep-quant.vercel.app/#practice) | Start a timed set. Inspect worked steps, skipped questions and distractor feedback after scoring. |

**What runs where.** The server generates fresh challenges. The public bank starts from 72 recorded drafts. Decisions, revisions, scoring and JSON releases run in the current tab. Closing the tab ends that session. The bench includes 288 recorded solver runs across 36 questions. Custom edits compare choices exactly against a verified answer and hold unfamiliar wording. Public note search uses shared terms. The local Python service runs Qwen batches, semantic retrieval, fresh solver checks, persistent review and PDF exports.

## A correct key can still hide a bad question

A taxi travels at 75 and 50 km/h, stops for 27 minutes and averages 56 km/h. With equal leg distances, only **378 km** fits. Remove the words *of equal distance* and a second journey of about **242.31 km** also fits. The validator holds the question even when the second answer is missing from the choices.

[![Two possible journeys meeting the same average speed and stop duration. Open the interactive proof.](docs/Journeys.gif)](https://athenaprep-quant.vercel.app/#check)

[Change the stop length and test a key](https://athenaprep-quant.vercel.app/review.html#check) · [Inspect the proof code](app/certify.py) · [See all 12 defect cases](data/inspection/report.json)

## What to review

| Assignment deliverable | Where to look |
|---|---|
| AI authoring and difficulty variation | [Live generation](https://athenaprep-quant.vercel.app/#challenge) · [Batch input](docs/batch.json) · [Captured writer and reader calls](data/inspection/items/04.json) |
| At least 20 generated examples with solutions | [Solve 24 questions](https://athenaprep-quant.vercel.app/review.html#solve) · [Worked PDF](docs/AthenaPrep-24-Verified.pdf) · 7 Easy, 9 Medium, 8 Hard |
| Structured output | [Student JSON](data/inspection/student.json) · [Instructor JSON with distractor feedback](data/inspection/instructor.json) · [API contract](web/openapi.json) |
| Incorrect keys, ambiguity and duplication | [Validator](app/certify.py) · [Checks on 252 deliberate changes](data/unseen/mutations.json) · [Revision and release tests](tests/test_certification.py) |
| Reference-based verification | [Architecture](docs/Architecture.md) · [Retrieval comparison](data/scope/report.json) · [Past-paper analysis](docs/Past-papers.md) |
| Accuracy, explanation quality and difficulty | [Results](https://athenaprep-quant.vercel.app/review.html#results) · [Grading rubric and failure analysis](docs/Submission.md) · [Verification record](docs/Submission-checks.txt) |
| Human quality assurance | [Review workflow demo](https://athenaprep-quant.vercel.app/review.html#demo) · [Concurrent edit, access and withdrawal tests](tests/test_database.py) |

<details>
<summary><strong>Try sample QA-S05</strong> · Two speeds, one halt and an unknown distance</summary>

A tour bus based in Surat travels two legs of equal distance at 60 and 40 km/h respectively. Including a single 18-minute halt, the overall average speed is 45 km/h. Find the total distance in km.

| A | B | C | D |
|---|---|---|---|
| 108 | 13.5 | 135 | 216 |

<details>
<summary>Reveal the derivation and check</summary>

Let the total distance be D km. Each leg is D/2 km. The two travel times and the stop must add up to the full trip time.

$$\frac{D}{120}+\frac{D}{80}+\frac{18}{60}=\frac{D}{45}$$

Solving gives **D = 216 km**, choice D. The two legs take 108 and 162 minutes. With the halt, 216 km takes 288 minutes, giving exactly 45 km/h. The usual trap is to assume equal times.

</details>
</details>

## How local authoring works

```mermaid
flowchart LR
  A[Topic and difficulty] --> B[Retrieve method notes]
  B --> C[Qwen selects facts and context]
  C --> D[Render question and solution]
  D --> E{One correct choice?}
  E -->|No or unknown| F[Hold with reason]
  E -->|Yes| G{Quality and duplicate checks}
  G -->|Flagged| F
  G -->|Clear| H[Blind human review]
  H -->|Revise| D
  H -->|Approve| I[Recheck before export]
  style F fill:#ffebd8,stroke:#e89149,color:#713410
  style I fill:#cdf6ec,stroke:#24877c,color:#103f3a
  style H fill:#ece4ff,stroke:#8961cb,color:#31215d
```

- **Hosted challenge.** A server-side SmolLM2 model ranks four fresh sets of numerical facts without seeing an answer. Python renders the selected problem and four teaching steps. A separate verifier recovers the printed conditions and tests each option. The [six public sample responses](docs/load/public-challenge.json) include inference scores and proof results.
- **Full local studio.** FastAPI and PostgreSQL coordinate durable work for 18 methods with two targets each. LangChain builds prompts and the OpenAI SDK calls local Qwen through Ollama. LlamaIndex prepares method notes. BM25, Chroma, FAISS and Hugging Face encoders support retrieval and duplicate checks. Exact arithmetic and Z3 test the recovered constraints.
- **Unrestricted experiment.** The writer gets a brief without a key. A second reading can repeat the first mistake. Additional independent calculations cover selected relations. Every free-form draft stays outside the release bank.
- **Academic review.** A reviewer solves blind, estimates difficulty and grades correctness, completeness and clarity from 0 to 2 each. Approval requires full correctness and at least 5/6. Each download rechecks the approved revision. Student exports omit keys and explanations.

## Results and limits

| Experiment | Finding | Interpretation |
|---|---|---|
| [24 controls and 12 changed items](data/inspection/report.json) | 24/24 valid passes under both policies. Holds rose from 8/12 to 12/12. | Zero incorrect numerical keys among the revised passes. The four new holds include an answer leak and stale wording. |
| [120 Hard requests to Qwen](https://athenaprep-quant.vercel.app/review.html#hard) | 120 matching keys, 99 clear initially, 114 after bounded redraws. | Six wording holds. **The 119-clear target was missed.** [All attempts](data/qualification/report.json) |
| [120 CAT-style problems](data/challenge_run/report.json) and [360 fresh follow-ups](data/confirm/report.json) | 120/120 and 360/360 matching keys. All 480 and 2,160 planted changes rejected. | Six controlled methods with different facts. These results cannot establish an accuracy rate across CAT. |
| [Explanation and level checks](data/unseen/report.json) | 32/36 acceptable explanations and 29/36 level matches. | Assistant rubric. Teacher calibration is pending. [Editorial hints](app/hints.py) replace unreliable raw hints in the submission set. |
| [36 unfamiliar briefs](data/reserve/report.json) | 19/36 usable, 25/36 correct keys. Level matches rose from 28 to 29. | Two incorrect keys escaped automatic flags. [After inspection](data/field/regression.json), 29 keys matched and none of 19 unflagged drafts had a wrong key. |
| [Eight further briefs](data/field/diagnostic.json) | 5/8 correct on the first run. [Development replay](data/field/followup.json) reached 7/8. | One geometry draft was missing. The replay measures fixes on known inputs. |
| [30 retrieval probes](data/scope/report.json) | The number of unrelated requests declined by the retriever rose from 1/12 to 9/12. Relevant top-three hits fell from 17/18 to 13/18. | Keep retrieval advisory. A matching reference cannot establish a correct key. |

<details>
<summary><strong>Why we kept free-form authoring separate</strong></summary>

Both calls proposed 81 for the [logarithm of 6561 to base 3](data/reserve/revised/06.json). Repeated division gives 8 and raising 3 to that power recovers 6561. The independent calculation now surfaces the correction while preserving the original error.

On [ten adaptations of actual past papers](docs/Past-papers.md), the open development pipeline returned four conflicting readings and six missing drafts. Only one proposed key matched. None passed. The six hosted methods are original exercises inspired by the reasoning in those papers. They do not reproduce the original wording.

Next steps are a new external holdout, blind grading by two teachers, resolution of disagreements and difficulty calibration against student responses.

</details>

## Run the prototype

The [hosted studio](https://athenaprep-quant.vercel.app/) is ready to use. The full authoring workspace runs locally with Python 3.12, uv, Node.js 24, Make and PostgreSQL 17. From a checkout, start a dedicated database and import the recorded bank.

~~~sh
docker compose up -d --wait postgres
make replay
~~~

Open [the local studio](http://localhost:8765). To generate fresh batches, start Ollama and use a second terminal.

~~~sh
uv run --frozen python -m scripts.prepare_model 4B
make worker
~~~

[Full setup and dependencies](docs/Setup.md) · [Docker and load tests](docs/Release-checks.md) · [Environment settings](.env.example) · [Third-party notices](docs/Third-party-notices.txt)

### Reproduce the checks

~~~sh
make test
uv run --frozen playwright install chromium --only-shell
make browser
make evaluate
~~~

The [local run](docs/Submission-checks.txt) passed 254 tests, checked 64 page, theme and screen-size combinations, and reproduced 31 result files. Earlier load runs recorded [5,020 requests](docs/load/submission-http.json) and [2,021 more during generation](docs/load/hard-concurrent.json) with zero HTTP errors. The latter included a 17.91-second maximum. See the [four concurrent previews](docs/load/submission-preview.json) and [eight queued jobs](docs/load/submission-queue.json) for inference timings.

**Operating boundary.** This is an academic screening prototype by Akash Jadon. The public service is for individual evaluation. Browser decisions have no institutional authority. Its model runs on the server and may take a few seconds to start. The full studio defaults to trusted loopback access. Shared deployments would need individual accounts, persistent quotas, operational monitoring and tested backups.
