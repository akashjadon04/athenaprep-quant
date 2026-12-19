"""Run local retrieval, challenge checks and paired analysis from frozen model calls."""

import copy
import json
import statistics
from fractions import Fraction
from pathlib import Path

from app.domain import RULES
from app.engine import audit, choice_set, explanation
from app.search import index

ROOT = Path("data")
DEV = [
    ("Time on the road plus a lunch break", 0),
    ("Closing velocity on a straight highway", 1),
    ("Two solutions with different sugar fractions", 9),
    ("profit as percentage of cost price", 13),
    ("A discounted marked price and a second discount", 14),
    ("juice removed twice then replaced", 10),
    ("A van leaves before another faster vehicle", 3),
    ("Equal lengths including a pause", 4),
    ("Which integer is prime?", None),
    ("Area inside a circle", None),
    ("Calculate simple interest", None),
    ("Permutations of letters", None),
]
HOLD = [
    ("Convert a trip in hours to minutes and include rest", 0),
    ("Cars moving towards one another from opposite ends", 1),
    ("Out and back over the same path without breaks at unequal speeds", 2),
    ("How long after the late starter departs will the faster rider catch up?", 3),
    ("Infer kilometres from the overall average with a break and equal legs", 4),
    ("Same appointment but arriving early or late depending on speed", 5),
    ("How much sweetener remains after adding pure sugar to a blend?", 6),
    ("Tea as a share of total parts in a blend", 7),
    ("Bring down the salt fraction with fresh water", 8),
    ("How many kilograms of the higher concentration should be blended?", 9),
    ("After two identical withdrawals and refills find the original juice left", 10),
    (
        "Find original syrup strength from the diluted concentration after one withdrawal",
        11,
    ),
    ("A single markdown on a price tag, what will I pay?", 12),
    ("Recover purchase cost from a known selling value and profit rate", 13),
    ("One coupon after another on the reduced amount", 14),
    ("Compute turnover growth after demand drops and prices increase", 15),
    ("Two equal receipts with one gain and one loss. Find loss overall", 16),
    (
        "Set a list price to earn a required profit after the agent takes commission and the buyer gets a discount",
        17,
    ),
    ("Probability of drawing two red cards", None),
    ("Factor a cubic polynomial", None),
    ("Surface area of a cone", None),
    ("Find the median age in a group", None),
    ("Number of possible circular seatings", None),
    ("Count divisors of a positive integer", None),
]


def retrieval():
    ix = index()

    def similarity(query):
        return float((ix.vec @ ix.vector(query)).max())

    dev = [dict(query=q, expected=i, similarity=similarity(q)) for q, i in DEV]
    threshold = max(
        [k / 100 for k in range(1, 100)],
        key=lambda v: sum(
            (r["similarity"] >= v) == (r["expected"] != None) for r in dev
        ),
    )
    raw = []
    summaries = []
    for mode in ["BM25", "Dense", "Hybrid", "Rerank"]:
        results = []
        for q, expected in HOLD:
            ix.vector.cache_clear()
            row = ix.search(q, mode)
            ids = [int(c["id"][3:]) - 1 for c in row["cards"]]
            score = similarity(q)
            accept = score >= threshold
            rank = ids.index(expected) + 1 if expected in ids and accept else 0
            results.append(
                dict(
                    method=mode,
                    query=q,
                    expected=expected,
                    ids=ids,
                    rank=rank,
                    accepted=accept,
                    similarity=score,
                    ms=row["ms"],
                )
            )
        raw += results
        valid = results[:18]
        misses = [r["query"] for r in valid if not r["rank"]]
        summaries.append(
            dict(
                method=mode,
                hits=18 - len(misses),
                misses=misses,
                mrr=round(sum(1 / r["rank"] for r in valid if r["rank"]) / 18, 3),
                abstain=sum(not r["accepted"] for r in results[18:]),
                ms=round(statistics.mean(r["ms"] for r in results), 1),
            )
        )
    return summaries, dict(
        development=dev, threshold=threshold, held=raw, snapshot=ix.digest
    )


def challenge():
    rows = []
    for i, r in enumerate(RULES):
        args = r.examples[0]
        opts, key = choice_set(i, args, 902 + i)
        item = dict(
            stem=r.render(args),
            rule=i,
            args=list(args),
            options=opts,
            key=key,
            steps=explanation(i, args),
        )
        neighbour = dict(stem=r.render(r.examples[1]), rule=i, args=list(r.examples[1]))

        def record(kind, example, expected, bank):
            checks = audit(example, bank)
            flags = checks["flags"]
            rows.append(
                dict(
                    kind=kind,
                    input=example,
                    bank=bank,
                    expected=expected,
                    flags=flags,
                    correct=expected in flags if expected else not flags,
                )
            )

        record("Clean controls", item, None, [neighbour])
        if i % 2 == 0:
            record("Wrong key", dict(item, key=(key + 1) % 4), "Wrong key", [])
            altered = copy.deepcopy(item)
            altered["options"][(key + 1) % 4] = (
                str(Fraction(opts[key]) * 2).split("/")[0]
                + "/"
                + str((Fraction(opts[key]) * 2).denominator * 2)
            )
            record("Equivalent options", altered, "Equivalent options", [])
            bad = copy.deepcopy(item)
            bad["steps"][1] = bad["steps"][1].replace(str(args[0]), str(args[0] + 1), 1)
            if bad == item:
                bad["steps"][1] = "0 + " + bad["steps"][1].replace(" = ", " + 1 = ")
            record("Faulty reasoning", bad, "Explanation mismatch", [])
        else:
            changed = list(args)
            changed[0] += 1
            record(
                "Changed fact",
                dict(item, stem=r.render(changed)),
                "Constraint drift",
                [],
            )
            record(
                "Omitted fact",
                dict(item, stem=r.render(args).replace(str(args[0]), "", 1)),
                "Unverified wording",
                [],
            )
            record(
                "Paraphrase",
                item,
                "Duplicate",
                [dict(item, stem="Consider the following case. " + item["stem"])],
            )
    summary = []
    for kind in dict.fromkeys(r["kind"] for r in rows):
        subset = [r for r in rows if r["kind"] == kind]
        summary.append(
            dict(
                kind=kind,
                n=len(subset),
                caught=sum(bool(r["flags"]) for r in subset),
                reason=sum(r["correct"] for r in subset),
            )
        )
    return summary, rows


def read(path):
    return json.loads(path.read_text())


def write(name, value):
    (ROOT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def compare():
    pairs = []
    for i in range(18):
        raw = [
            read(ROOT / "paired" / mode / f"{i:02}.json") for mode in ("Off", "Hybrid")
        ]
        assert raw[0]["args"] == raw[1]["args"]
        result = [int(not r["checks"]["flags"]) for r in raw]
        pairs.append(
            dict(
                rule=i,
                off=result[0],
                hybrid=result[1],
                change=result[1] - result[0],
                seconds=[
                    round(
                        sum(r["trace"][a]["seconds"] for a in ("writer", "reader")), 2
                    )
                    for r in raw
                ],
            )
        )
    return dict(
        wins=sum(p["change"] == 1 for p in pairs),
        losses=sum(p["change"] == -1 for p in pairs),
        ties=sum(p["change"] == 0 for p in pairs),
    ), pairs


def trials():
    rows = []
    for folder in sorted((ROOT / "trials").glob("athena-*")):
        samples = [read(f) for f in sorted(folder.glob("*.json"))]
        if samples:
            rows.append(
                dict(
                    name=samples[0]["model"],
                    n=len(samples),
                    passed=sum(not s["checks"]["flags"] for s in samples),
                    seconds=round(
                        statistics.mean(
                            sum(
                                s["trace"][who]["seconds"]
                                for who in ("reader", "writer")
                            )
                            for s in samples
                        ),
                        2,
                    ),
                )
            )
    return rows


def build():
    report = {}
    first = []
    for file in sorted((ROOT / "first").glob("*.json")):
        b = read(file)
        first.append(
            dict(
                file=file.stem,
                skill=b["skill"],
                flags=b["checks"]["flags"],
                stem=b["stem"],
            )
        )
    assert len(first) == 36
    report["first"] = first
    report["retrieval"], raw = retrieval()
    write("retrieval.json", raw)
    report["challenge"], rows = challenge()
    write("challenge.json", rows)
    report["pairs"], pairs = compare()
    write("comparisons.json", pairs)
    report["trials"] = trials()
    if (ROOT / "audit.json").exists():
        labels = read(ROOT / "audit.json")
        matrix = [[0] * 3 for _ in range(3)]
        for row in labels:
            if row["level"] is not None:
                matrix[(row["id"] % 6) // 2][row["level"]] += 1
        f1 = statistics.mean(
            2 * matrix[i][i] / max(1, sum(matrix[i]) + sum(r[i] for r in matrix))
            for i in range(3)
        )
        report["rubric"] = dict(
            matrix=matrix,
            f1=round(f1, 3),
            accuracy=round(100 * sum(r["valid"] for r in labels) / len(labels), 1),
            explanation=round(statistics.mean(sum(r["grades"]) for r in labels), 2),
            source="Assistant audit of first drafts · unblinded · excludes unrated items from difficulty",
        )
    write("scorecard.json", report)
    print({k: v for k, v in report.items() if k != "first"})


if __name__ == "__main__":
    build()
