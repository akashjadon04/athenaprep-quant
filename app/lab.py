"""Staff-only rehearsal tools. All experiments are isolated from live revisions."""

import json
from collections import Counter
from copy import deepcopy
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .domain import RULES, identity, fmt, proof
from .editorial import classification, refine
from .certify import verify as audit
from .lessons import FORMS

BASE = Path("data/unseen")


@lru_cache
def record(n):
    try:
        item = json.loads((BASE / f"{n:02}.json").read_text())
    except FileNotFoundError as error:
        raise HTTPException(404, "Unknown benchmark record") from error
    if "stem" not in item:
        raise HTTPException(409, "No output for this record")
    return item


@lru_cache
def inventory():
    result = []
    for file in sorted(BASE.glob("[0-9][0-9].json")):
        n = int(file.stem)
        try:
            r = refine(record(n))
        except HTTPException:
            continue
        result.append(
            dict(
                record=n,
                **{
                    key: r[key]
                    for key in (
                        "stem",
                        "topic",
                        "level",
                        "unit",
                        "options",
                        "skill",
                        "variant",
                    )
                },
            )
        )
    for q in extra_items().values():
        result.append(
            {
                k: q[k]
                for k in (
                    "record",
                    "stem",
                    "topic",
                    "level",
                    "unit",
                    "options",
                    "skill",
                    "variant",
                )
            }
        )
    return result


@lru_cache
def extra_items():
    path = Path("data/transfer/practice.json")
    return (
        {r["record"]: r for r in json.loads(path.read_text())} if path.exists() else {}
    )


def skills():
    return [
        dict(
            id=i,
            topic=identity(i)[0],
            level=identity(i)[1],
            core_level=classification(i, 0)[0],
            alternate_level=classification(i, 1)[0],
            skill=r.name if i != 16 else "Equal selling prices",
            direct=FORMS[i][1],
            transfer=FORMS[i][2],
        )
        for i, r in enumerate(RULES)
    ]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TestEdit(Payload):
    record: int = Field(ge=0, lt=36)
    fault: Literal[
        "clean",
        "wrong_key",
        "duplicate",
        "missing",
        "quantity",
        "steps",
        "equivalent",
        "reference",
        "custom",
    ]
    stem: str | None = Field(default=None, max_length=1200)
    key: int | None = Field(default=None, ge=0, le=3)
    options: list[str] | None = Field(default=None, min_length=4, max_length=4)


def experiment(data, *, historical=False):
    # Reproduce the original mutation run without applying today's policy.
    from .engine import audit as legacy_audit

    r = deepcopy(record(data.record)) if historical else refine(record(data.record))
    fault = data.fault
    bank = []
    if fault == "wrong_key":
        r["key"] = (r["key"] + 1) % 4
    if fault == "equivalent":
        value = Fraction(r["options"][r["key"]])
        r["options"][(r["key"] + 1) % 4] = (
            f"{value.numerator * 2}/{value.denominator * 2}"
        )
    if fault == "duplicate":
        parent = deepcopy(r)
        parent["stem"] = "A comparable scenario. " + r["stem"]
        bank = [parent]
    if fault == "steps":
        r["steps"][1] = r["steps"][1].split(" = ")[0] + " = 0 " + r["unit"]
    if fault == "reference":
        r["evidence"]["cards"][0]["id"] = "MISSING"
    if fault == "quantity":
        r["stem"] = r["stem"].replace(str(r["args"][0]), str(r["args"][0] + 1), 1)
    if fault == "missing":
        r["stem"] = (
            r["stem"].replace(" of equal distance", "")
            if r["rule"] == 4
            else r["stem"].replace(str(r["args"][0]), "", 1)
        )
    if fault == "custom":
        if (
            not data.stem
            or data.key is None
            or not data.options
            or any(len(o) > 48 for o in data.options)
        ):
            raise HTTPException(422, "Provide a question, four short options and a key")
        r.update(stem=data.stem, options=data.options, key=data.key)
    trips = []
    if r["rule"] == 4 and r["stem"] == record(data.record)["stem"].replace(
        " of equal distance", ""
    ):
        a, b, delay, speed = r["args"]
        for j, distance in enumerate(proof(4, tuple(r["args"]), "missing")):
            first = distance * a / (a + b) if j else distance / 2
            second = distance - first
            minutes = first * 60 / a + second * 60 / b + delay
            if distance * 60 != minutes * speed:
                raise ValueError("Inconsistent witness")
            trips.append(
                dict(
                    distance=fmt(distance),
                    first=fmt(first),
                    second=fmt(second),
                    minutes=fmt(minutes),
                    delay=delay,
                    speed=speed,
                    a=a,
                    b=b,
                    label="Equal driving times" if j else "Equal distances",
                )
            )
    return dict(
        trips=trips,
        stem=r["stem"],
        options=r["options"],
        unit=r["unit"],
        key=r["key"],
        steps=r["steps"],
        checks=(legacy_audit if historical else audit)(r, bank),
        references=r["evidence"]["cards"],
        compared=bank[0]["stem"] if bank else None,
    )


class Answer(Payload):
    record: int = Field(ge=0, lt=84)
    answer: int = Field(ge=-1, le=3)


class Attempt(Payload):
    answers: list[Answer] = Field(min_length=1, max_length=48)


def grade(submission):
    seen = set()
    items = []
    buckets = Counter()
    for row in submission.answers:
        if row.record in seen:
            raise HTTPException(422, "Duplicate question")
        seen.add(row.record)
        if row.record >= 36:
            r = extra_items().get(row.record)
            if not r:
                raise HTTPException(404, "Unknown practice question")
        else:
            r = refine(record(row.record))
        mark = 0 if row.answer == -1 else 3 if row.answer == r["key"] else -1
        buckets[mark] += 1
        items.append(
            dict(
                record=row.record,
                answer=row.answer,
                key=r["key"],
                score=mark,
                steps=r["steps"],
                diagnosis=(
                    "Left unanswered"
                    if row.answer < 0
                    else r["option_notes"][row.answer]
                    if "option_notes" in r
                    else "Correct result"
                    if mark == 3
                    else "Compare your result with the checked reference solution."
                ),
                reference=None
                if row.record >= 36
                else next(
                    c
                    for c in r["evidence"]["cards"]
                    if c["id"] == f"QA-{r['rule'] + 1:02}"
                ),
            )
        )
    return dict(
        items=items,
        total=sum(x["score"] for x in items),
        maximum=3 * len(items),
        correct=buckets[3],
        incorrect=buckets[-1],
        skipped=buckets[0],
    )
