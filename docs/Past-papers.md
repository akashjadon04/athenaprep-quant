# What a past paper adds to the design

The [2024 Slot 2 Quant paper](https://online.2iim.com/CAT-question-paper-pdf/CAT%202024%20QUANT%20Slot-2.pdf) and [2023 Slot 2 Quant paper](https://online.2iim.com/CAT-question-paper-pdf/CAT%202023%20QUANT%20Slot-2%20%281%29.pdf) are third-party reproductions hosted by 2IIM. The ten selected problems below are a difficult coverage diagnostic. They are a convenience sample, with no claim of representativeness or official answer-key validation. No source PDF, answer choices or verbatim question text is redistributed. The original 24-question sample is separate.

The [input briefs](../data/papers/briefs.json) retain the mathematical facts. They use different settings or phrasing, integer units where necessary and no supplied answers. A local 9B writer and a separate reading by the same model attempted each. The [answer map](../data/papers/map.json) is only opened at scoring. A second [offline calculation](../scripts/paper_checks.py) checks the references below. These are **author calculations**, never measurements of a model solving the official paper. The test used the intermediate free-form pipeline in [scripts/papers.py](../scripts/papers.py). Its model, arithmetic, flags and missing outputs remain available in [the result file](../data/papers/report.json).

| Paper and skill | Independent calculation | Result and design lesson |
|---|---|---|
| 2024 · Successive owners | Selling at 81% recovers ₹4,860, so original cost is ₹6,000. The second transfer is worth 117% of this. | ₹2,160 gain. Track whose cost is used. |
| 2024 · Overlap | The two group totals of ₹1.2m and ₹1.8m include the middle twice. The ends total ₹1m. The middle therefore totals ₹1m. The ends are ₹0.2m and ₹0.8m. | (2 × 0.2 + 1 + 3 × 0.8) million / 40 = ₹95,000. Remove overlaps before applying increases. |
| 2024 · Inradius | The horizontal and vertical edges have lengths 6 and 8. The third side is 10. Area is 24 and semiperimeter is 12. | 24 / 12 = 2. Distinguish the inscribed circle from the circumscribed one. |
| 2024 · Compound growth | The common ten half-years cancel. The remaining comparison is ₹22,000 × 1.02² versus 1.10 times the unknown sum. | ₹20,808. Match periods before comparing rates. |
| 2024 · Travel schedule | The last third takes two thirds of scheduled time at 40 km/h. Scheduled average is 80 km/h. At 60 the time is four thirds as long. | A 210-minute delay implies a 630-minute trip, arriving at 19:30. The benchmark requests minutes. |
| 2024 · Sequential dilution | After adding water, let acid and water each be x litres. Then (x + 15) / (2x + 15) = 4/5 gives x = 5. | Original water to acid is 3 to 5, requested as 60%. Undo the first addition. |
| 2023 · Pay shares | Use 100 people and a total payroll of 6 units. Per-person pay is 1/20 in the smaller group and 5/80 outside it. | Ratio 4 to 5, requested as 80%. Weight by staff counts. |
| 2023 · Repurchase | First sale earns ₹200. Repurchasing for ₹960 means another ₹300 profit is needed. | 31.25% or 3,125 basis points. The new cost is the denominator. |
| 2023 · Joint crossing | Time is 0.225 / 90 hours. The third rider must close a 0.054 km gap to the leader during that time. | 40 + 0.054 / 0.0025 = 61.6 km/h. The requested integer is 616 tenths. |
| 2023 · Repeated dilution | Each step retains 9/10 of the milk. The sixth power exceeds one half and the seventh falls below it. | 7 operations. Check the strict inequality on either side. |

## Outcome

One proposed numerical key matched across ten assignments. All four returned drafts had a reader disagreement. Six did not yield a checkable draft. Zero passed the experimental checks. The cosine threshold suggested a nearby reference for eight of these ten prompts. None of the ten requested targets is fully described by a supported proof. A retrieved method can sound relevant without validating the new conditions.

The controlled studio already exercises some related building blocks. QA-S05 uses a hidden journey distance, QA-S13 a second withdrawal and QA-S21 two different profit bases. These examples have narrower targets. Highest priority for subsequent work is independently reviewed multi-stage story problems with explicit quantities, time periods and owners. Re-evaluate on a different paper after freezing that extension.

## From a past-paper idea to an original challenge

The interactive CAT challenge adds six new forms. Each changes the facts and target. Their source papers are linked above and within the studio. This is a construction test of six forms with multiple constraints. It does not estimate performance on a randomly chosen CAT question.

| Slot 2 source | Original question design | Independent numerical check |
|---|---|---|
| 2023 · Joint crossing | Compute a delayed rider’s speed from two initial gaps and a meeting point | Simulate the first two positions at integral seconds, then reconstruct the third rider’s travel time |
| 2024 · Schedule | Recover a route length from an allocated time share and an actual stop | Search possible timetable minutes and reproduce the difference |
| 2024 · Dilution | Undo a partial withdrawal between two changes of concentration | Enumerate initial volumes and carry each mixture forward |
| 2023 · Repeated dilution | Find cumulative refill volume at the first strict threshold crossing | Simulate individual withdrawals without a closed-form power |
| 2024 · Overlap | Apply different bonus rates to wages reconstructed from all three pair totals | Recover a pay difference, solve the remaining wages and check the remaining total |
| 2023 · Repurchase | Invert a commission on the second sale to attain an overall profit | Balance the profit from each deal against the original cost |

[Generation protocol](../data/challenge_run/protocol.json) · [120 original questions](../data/challenge_run/report.json) · [Separate calculations](../scripts/recheck.py) · [Explanation checks](../app/solution_check.py)

The model chooses one of four proposed sets of facts. It never sees the answer. Each choice is tested against the displayed question, and the steps are checked against the recovered facts. The solutions use controlled language. Hard describes the interactions in these methods. A teacher or student study could reasonably place some at Medium.
