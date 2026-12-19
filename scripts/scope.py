"""Fit only on historical queries. Evaluate both abstention rules on new probes."""

import json
from pathlib import Path
from scripts.holdout import save, sha
from app.reference import retrieve
from app.search import index

BASE = Path("data/scope")


def calibrate():
    history = json.loads(Path("data/retrieval.json").read_text())
    training = [
        *history["development"],
        *(r for r in history["held"] if r["method"] == "Rerank"),
    ]
    rows = [
        dict(query=q["query"], expected=q["expected"], **retrieve(q["query"]))
        for q in training
    ]

    # An unrelated reference is twice as costly as declining a relevant query.
    def loss(c):
        return sum(
            2 if r["expected"] is None else 1
            for r in rows
            if (r["relevance"] >= c) != (r["expected"] is not None)
        )

    cutoff = min((i / 4 for i in range(-60, 61)), key=lambda c: (loss(c), -c))
    return dict(
        snapshot=index().digest,
        cutoff=cutoff,
        cost=loss(cutoff),
        training=rows,
        probes=sha(BASE / "probes.json"),
    )


def evaluate(config):
    assert sha(BASE / "probes.json") == config["probes"]
    probes = json.loads((BASE / "probes.json").read_text())
    history = json.loads(Path("data/retrieval.json").read_text())
    rows = []
    for expected, query in probes:
        r = retrieve(query)
        rows.append(
            dict(
                query=query,
                expected=expected,
                **r,
                original=r["similarity"] >= history["threshold"],
                revised=r["relevance"] >= config["cutoff"],
            )
        )
    stats = {}
    for label in ("original", "revised"):
        stats[label] = dict(
            held=sum(r["expected"] is None and not r[label] for r in rows),
            correct=sum(r[label] and r["expected"] == r["ids"][0] for r in rows),
            hit3=sum(r[label] and r["expected"] in r["ids"] for r in rows),
            declined=sum(r["expected"] is not None and not r[label] for r in rows),
        )
    return dict(rows=rows, stats=stats, cutoff=config["cutoff"])


if __name__ == "__main__":
    calibration = calibrate()
    save(BASE / "calibration.json", calibration)
    report = evaluate(calibration)
    print(calibration["cutoff"], report["stats"])
    save(BASE / "report.json", report)
