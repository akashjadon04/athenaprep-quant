"""Assemble staff-only learning material and record the current automatic checks."""

from pathlib import Path
import json
from fractions import Fraction
from app.editorial import audit, refine
from app.lab import inventory, record, extra_items
from .holdout import save
from .oracles import answers
from .final_types import verified


def build():
    solutions = json.loads(Path("data/unseen/solutions.json").read_text())
    values = [Fraction(s["value"]) for s in solutions] + list(
        map(Fraction, [*answers(), *verified()])
    )
    paper = []
    for public in inventory():
        n = public["record"]
        if n < 36:
            r = refine(record(n))
            evidence = audit(r, [])
            assert (
                not evidence["flags"]
                and len(evidence["witnesses"]) == 1
                and sum(evidence["substitution"]) == 1
            )
            ref = f"unseen/{n:02}.json"
            origin = "Exact production rules and substitution"
            rationale = r["level_reason"]
        else:
            r = extra_items()[n]
            ref = r["source"]
            origin = "Reference brief and independent case calculation"
            rationale = "Editorial target assigned before model inference"
        key = r["key"]
        nums = list(map(Fraction, r["options"]))
        assert len(set(nums)) == 4 and nums[key] == values[n] and r["steps"]
        paper.append(
            dict(
                **public,
                key=key,
                solution=r["steps"],
                verification=origin,
                difficulty_basis=rationale,
                raw_record=ref,
                approved=False,
            )
        )
    assert len(paper) == len(values) == 84
    return paper


if __name__ == "__main__":
    paper = build()
    save(Path("data/study.json"), paper)
    print(f"Checked {len(paper)} questions against independent results")
