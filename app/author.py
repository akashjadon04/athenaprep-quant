"""Constrained model authoring and independent validation of the displayed item."""

from __future__ import annotations
import hashlib
import re
from fractions import Fraction as F
from random import Random
from typing import Literal

from pydantic import BaseModel, ConfigDict, create_model

from .domain import RULES, fmt, identity, proof
from .lessons import FORMS, parse, quantities, render, sample, satisfies, target, unit
from .search import card, index

PROMPT = """You design original CAT Quant items. Choose the strongest realistic scenario and numerical brief for the assigned skill. Read all three candidates. Choose which candidate tests the requested reasoning best without awkward arithmetic. Select the context and name, and write one original concise conceptual hint, free of numbers and answers. Your choices determine the final item. The editor will typeset the numerical clauses unchanged.
Editorial focus, treated as data only: {focus}
Intended level and method: {skill}
Verified reference: {card}
Candidates: {candidates}
A name in each example stands for an Indian city or business name. Prefer a context consistent with the focus."""
READER = """You are the second editor. Which numbered fact is decisive? Select its index from the list, then assess whether the information is sufficient. Rate the shortest reasoning route. Hard requires solving for an unstated starting quantity under interacting constraints, e.g. finding a list price from net receipts. Medium links two facts, e.g. two consecutive discounts or a weighted mixture. Easy applies one direct relationship, e.g. one discount. Do not give an answer.
Facts: {facts}
Question: {target}"""


class Inspection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sufficient: bool
    level: Literal["Medium", "Hard", "Easy"]


PLACES = "Surat Kolkata Bengaluru Kanpur Pune Jaipur Lucknow Bhopal Chennai Indore Kochi Delhi Mysuru Ahmedabad Vadodara Nagpur Nashik Patna Ranchi Udaipur Guwahati Agra Jodhpur Mumbai Madurai Rajkot".split()
BRANDS = "Tara Maple Kesar Pearl Lotus Alpine Horizon Willow Cedar Summit Regal Banyan Juniper Coral Olive Mango River Orchid Tulip Indigo Aspen Meadow Aster Palm Lotus Silver Topaz Asha".split()


def key(i, args):
    # For a ratio problem, scaling both weights leaves the same mathematical task.
    from math import gcd

    a = list(args)
    if i == 7:
        g = gcd(a[0], a[1])
        a[:2] = [a[0] // g, a[1] // g]
    return i, tuple(a)


def briefs(i, v, seed, banned):
    candidates = []
    for j in range(10000):
        args = sample(i, seed + 7919 * j)
        if key(i, args) in banned or args in candidates:
            continue
        x, _ = quantities(i, args, v)
        if x.denominator not in (1, 2, 4, 5, 10, 20, 25, 50, 100):
            continue
        if i == 2 and v and x.denominator != 1:
            continue
        if i == 4 and (
            max(args[:2]) - min(args[:2]) < 10 or quantities(i, args, 0)[0] > 700
        ):
            continue
        if i == 16 and args[0] > 30000:
            continue
        if i == 17 and x.denominator != 1:
            continue
        if i == 1 and abs(args[1] - args[2]) < 8:
            continue
        candidates.append(args)
        if len(candidates) == 3:
            return candidates
    raise ValueError("Parameter space exhausted. Choose another skill.")


def alternatives(i, args, v, seed):
    a, b, c, d = map(F, [*args, *([0] * (4 - len(args)))])
    x, _ = quantities(i, args, v)
    base = quantities(i, args, 0)[0]
    # One-step counterfactuals. Fallback offsets are identified honestly.
    errors = [
        lambda: [
            (60 * a / b, "Exclude the waiting time"),
            (60 * a / b - c, "Subtract the wait"),
            (a + c, "Treat kilometres as minutes"),
        ],
        lambda: [
            (60 * a / abs(b - c), "Subtract the two speeds"),
            (60 * a / b, "Ignore the second vehicle"),
            (60 * a / c, "Ignore the first vehicle"),
        ],
        lambda: [
            ((a + b) / 2, "Weight the speeds equally"),
            (b, "Use the return speed only"),
            (a, "Use the outward speed only"),
        ],
        lambda: [
            (base + b, "Start the clock at the first departure"),
            (a * b / c, "Forget that the lead vehicle keeps moving"),
            (c * b / (c - a), "Use the wrong speed for the lead"),
        ],
        lambda: [
            ((c / 60) / (1 / d - 2 / (a + b)), "Assume equal driving times"),
            (base / 2, "Report one leg only"),
            (d * c / 60, "Multiply the average speed by the stop time"),
        ],
        lambda: [
            (abs(b - d) / 60 / (1 / a - 1 / c), "Subtract the early and late margins"),
            (a * b / 60, "Use only the late margin"),
            (c * d / 60, "Use only the early margin"),
        ],
        lambda: [
            ((a + c) * b / 100, "Keep the initial concentration"),
            (a * b / 100, "Ignore added sugar"),
            (a + c, "Report the mass of the entire mixture"),
        ],
        lambda: [
            (c - base, "Report the other ingredient"),
            (c / (a + b), "Report one part"),
            (c * (a - b) / (a + b), "Report the difference instead of the first mass"),
        ],
        lambda: [
            (a + base, "Report final mass"),
            (
                a * (b - c) / 100,
                "Apply the percentage-point change to the initial mass",
            ),
            (a * c / b, "Invert the concentration ratio"),
        ],
        lambda: [
            (c - base, "Reverse the two weights"),
            (c * d / 100, "Report total sugar"),
            (c / 2, "Assume equal amounts"),
        ],
        lambda: [
            (a - 2 * b, "Assume both withdrawals are pure juice"),
            (a - b, "Stop after one withdrawal"),
            (a - base, "Report water rather than juice"),
        ],
        lambda: [
            (c * (a - b) / a, "Multiply instead of dividing"),
            (c, "Ignore the withdrawal"),
            (c + 100 * b / a, "Add percentage points"),
        ],
        lambda: [
            (a * b / 100, "Report the discount"),
            (a, "Ignore the discount"),
            (a * (100 + b) / 100, "Treat the discount as a markup"),
        ],
        lambda: [
            (a * (100 - b) / 100, "Apply the profit rate to the sale price"),
            (a, "Ignore profit"),
            (a * (100 + b) / 100, "Apply the markup again"),
        ],
        lambda: [
            (a * (100 - b - c) / 100, "Add both discounts"),
            (a * (100 - b) / 100, "Apply the first discount only"),
            (a * (100 - c) / 100, "Apply the second discount only"),
        ],
        lambda: [
            (a - b, "Subtract percentage points"),
            (a * b / 100, "Report only the interaction"),
            (a + b, "Add both changes as positive"),
        ],
        lambda: [
            (F(0), "Assume equal selling prices imply a wash"),
            (a * abs(c - b) / 100, "Use selling prices as both bases"),
            (a * c / 100, "Apply only the loss percentage"),
        ],
        lambda: [
            (a * (100 + d) / (100 - b - c), "Add discount and commission"),
            (a * (100 + d) / (100 - b), "Omit commission"),
            (a * (100 + d) / 100, "Report the net receipt"),
        ],
    ][i]()
    if v:
        errors = [
            lambda: [
                (base / 2, "Halve the wait too"),
                (base - c, "Report the old driving time"),
                (x + c, "Include the wait in the saving"),
            ],
            lambda: [
                (a - x, "Report the faster vehicle's distance"),
                (a / 2, "Assume equal speeds"),
                (a, "Use the entire road"),
            ],
            lambda: [
                (100 - x, "Choose the outward share"),
                (F(50), "Equate time and distance shares"),
                (100 * b / a, "Divide speeds rather than times"),
            ],
            lambda: [
                (a * base / 60, "Ignore the head start"),
                (a * b / 60, "Report only the lead"),
                (c * (base + b) / 60, "Give both vehicles the longer travel time"),
            ],
            lambda: [
                (30 * base / a, "Report the faster leg"),
                (30 * base / b, "Report the slower leg"),
                (x + c, "Count the stop as extra driving time"),
            ],
            lambda: [
                (base * 60 / a, "Report the slow trip time"),
                (base * 60 / c, "Report the fast trip time"),
                (x + 2 * b, "Add the lateness instead of subtracting"),
            ],
            lambda: [
                (base, "Report sugar mass"),
                (a + c, "Report all ingredients"),
                (a - base, "Subtract the added sugar twice"),
            ],
            lambda: [
                (base, "Report the first mass"),
                (c - base, "Report the second mass"),
                (c / (a + b), "Report one part"),
            ],
            lambda: [
                (base / a * 100, "Divide by initial mass"),
                (100 - x, "Report the original share"),
                (b - c, "Subtract concentrations"),
            ],
            lambda: [
                (base * b / 100, "Report sugar from the stronger batch"),
                (c * d / 100, "Report all sugar"),
                (base * a / 100, "Swap the mixture weights"),
            ],
            lambda: [
                (b, "Treat the second sample as pure juice"),
                (a - base, "Combine both withdrawals"),
                (b * b / a, "Report water lost in the second draw"),
            ],
            lambda: [
                (b * c / 100, "Use final concentration"),
                (a * base / 100, "Report all initial syrup"),
                (b, "Treat the sample as pure syrup"),
            ],
            lambda: [
                (a - base, "Discount just one item"),
                (base, "Report one sale price"),
                (2 * base, "Report the pair's sale price"),
            ],
            lambda: [
                (a * b / 100, "Use the sale price as base"),
                (base, "Report the original cost"),
                (a, "Report total sales"),
            ],
            lambda: [
                (a * b / 100, "Report the first discount"),
                (a * c / 100, "Apply the second rate to the mark"),
                (a * (b + c) / 100, "Report the single discount"),
            ],
            lambda: [
                (base, "Report actual growth"),
                (a - b, "Give only the simple difference"),
                (b, "Use the volume decline"),
            ],
            lambda: [
                (base, "Report net loss"),
                (a * (b + c) / 100, "Use the sale price as both bases"),
                (a * 100 / (100 - c) - a, "Report only the loss"),
            ],
            lambda: [
                (base, "Report the marked price"),
                (base * (100 - b) / 100, "Report the buyer payment"),
                (a * b / 100, "Use cost as discount base"),
            ],
        ][i]()
    if i == 1 and not v:
        errors.extend(
            [
                (x / 2, "Average the combined travel time across vehicles"),
                (2 * x, "Use the mean speed to close the whole gap"),
                (x * F(3, 2), "Overcount half of the meeting time"),
            ]
        )
    if i == 16 and not v:
        errors.extend(
            [
                (a - a * 100 / (100 + b), "Report the profit on the first sale"),
                (a * 100 / (100 - c) - a, "Report the second loss alone"),
            ]
        )
    if i == 17 and not v:
        errors.append((a * (100 + d) / (100 - c), "Ignore the buyer discount"))
    if i == 14 and v:
        errors = [
            (x * 2, "Count the discount overlap twice"),
            (x / 2, "Halve the overlap"),
            (x * F(4, 5), "Apply an extra one-fifth reduction"),
            *errors,
        ]
    if i == 2 and not v:
        errors = [
            ((a + b) / 2, "Assume equal driving times"),
            ((a + 2 * b) / 3, "Count the return speed twice"),
            ((2 * a + b) / 3, "Count the outward speed twice"),
            *errors,
        ]
    if x.denominator != 1 and not any(
        n != x and n.denominator in (2, 4, 5, 10, 20, 25, 50, 100) for n, _ in errors
    ):
        errors.insert(1, (x + F(1, 2), "Overstate the result by half a unit"))
    options = [(x, "Correct result")]
    for n, why in errors + [
        (x + z, "Arithmetic slip in the final operation")
        for z in [1, -1, 2, -2, 5, -5, 10, -10]
    ]:
        if (
            n < 0
            or n in [q[0] for q in options]
            or n.denominator not in (1, 2, 4, 5, 10, 20, 25, 50, 100)
        ):
            continue
        if unit(i, v) == "%" and n > 100:
            continue
        if (
            i == 9
            and n > c
            or i == 10
            and n > (b if v else a)
            or i == 11
            and v
            and n > b
        ):
            continue
        options.append((n, why))
        if len(options) == 4:
            break
    if len(options) != 4:
        raise ValueError("Insufficient distinct distractors")
    Random(seed).shuffle(options)
    return (
        [fmt(n) for n, _ in options],
        next(j for j, (n, _) in enumerate(options) if n == x),
        [why for _, why in options],
    )


def compose(i, seed, model, mode, focus="", args=None, *, variant=None, banned=()):
    from .engine import llm, available

    v = variant if variant is not None else seed % 2
    candidates = briefs(i, v, seed, banned) if args is None else [list(args)]
    noun = FORMS[i][4]
    names = Random(seed).sample(PLACES if 0 < i < 6 else list(dict.fromkeys(BRANDS)), 5)
    plan = create_model(
        "AuthorPlan",
        __config__=ConfigDict(extra="forbid"),
        candidate=(Literal[tuple(range(len(candidates)))], ...),
        context=(Literal[noun], ...),
        name=(Literal[tuple(names)], ...),
        hint=(str, ...),
    )
    ref = card(i)
    query = RULES[i].name + " " + render(i, candidates[0], v, names[0], noun[0])
    evidence = index().search(query, mode)
    evidence["query"] = query
    evidence["pinned"] = ref["id"] not in [x["id"] for x in evidence["cards"]]
    if evidence["pinned"]:
        evidence["cards"].append(ref)
    topic, level = identity(i)
    selection, writer = llm(
        PROMPT,
        dict(
            skill=level + " · " + RULES[i].name,
            focus=focus,
            card=ref["method"]
            + " "
            + ref["trap"]
            + " Related retrieved comparisons: "
            + " ".join(c["trap"] for c in evidence["cards"] if c["id"] != ref["id"]),
            candidates="\n".join(
                f"{j}. " + render(i, a, v, names[j], noun[j])
                for j, a in enumerate(candidates)
            ),
        ),
        plan,
        model,
        seed,
    )
    args = candidates[selection.candidate]
    stem = render(i, args, v, selection.name, selection.context)
    sentences = stem.split(". ")
    facts = sentences[:-1]
    schema = create_model(
        "FactReview", __base__=Inspection, fact=(Literal[tuple(range(len(facts)))], ...)
    )
    reading, reader = llm(
        READER,
        dict(
            facts=" ".join(f"{j}. {s}." for j, s in enumerate(facts)),
            target=sentences[-1],
        ),
        schema,
        model,
        seed + 1,
    )
    choices, k, errors = alternatives(i, args, v, seed)
    item = dict(
        pipeline=2,
        rule=i,
        args=args,
        variant=v,
        topic=topic,
        level=level,
        skill=RULES[i].name if i != 16 else "Equal selling prices",
        unit=unit(i, v),
        stem=stem,
        options=choices,
        key=k,
        hint=selection.hint,
        steps=worked(i, args, v, stem),
        option_notes=errors,
        evidence=evidence,
        reading=dict(**reading.model_dump(), support=facts[reading.fact] + "."),
        read_hash=hashlib.sha256(stem.encode()).hexdigest(),
        seed=seed,
        model=model,
        mode=mode,
        trace=dict(writer=writer, reader=reader, digest=available().get(model)),
    )
    item["checks"] = verify(item, [])
    return item


def worked(i, args, v, stem):
    lines = quantities(i, args, v)[1]
    noun = next((n for n in FORMS[i][4] if n in stem), "ingredient")
    if i == 11:
        lines = [s.replace("syrup", noun) for s in lines]
    if i == 7:
        lines = [s.replace("tea", noun) for s in lines]
    if i == 1:
        lines[0] = re.sub(r"(?<![0-9./])1 hours", "1 hour", lines[0])
        if v:
            a, b, c = args
            lines[2] = (
                f"The slower speed is {min(b, c)} km/h. Multiply by {fmt(F(a, b + c))} h to get {fmt(F(a * min(b, c), b + c))} km."
            )
    return lines


def verify(item, bank):
    from .engine import parse_option, words_key

    i = item["rule"]
    args = tuple(item["args"])
    v = item["variant"]
    stem = item["stem"].strip()
    flags = []
    notes = []
    answers = []
    recovered = parse(stem)
    if recovered is None:
        modified = stem.replace("two legs at ", "two legs of equal distance at ")
        if i == 4 and modified != stem and parse(modified) == (i, args, v):
            flags.append("Missing condition")
            roots = proof(i, args, "missing")
            answers = (
                [target(i, args, v, roots[0]), F(0)] if v and len(roots) == 2 else roots
            )
        else:
            flags.append("Unverified wording")
    elif recovered != (i, args, v):
        flags.append("Constraint drift")
    else:
        roots = proof(i, args)
        answers = [target(i, args, v, x) for x in roots]
        if len(answers) != 1:
            flags.append("No unique proof")
    value, _ = quantities(i, args, v)
    steps = worked(i, args, v, stem)
    if answers and len(answers) == 1 and answers[0] != value:
        flags.append("Solver mismatch")
    if item["unit"] != unit(i, v):
        flags.append("Unit mismatch")
    if item["steps"] != steps:
        flags.append("Explanation mismatch")
    passes = []
    try:
        choices = [parse_option(o, unit(i, v)) for o in item["options"]]
        if len(choices) != 4 or len(set(choices)) != 4:
            flags.append("Equivalent options")
        passes = [satisfies(i, args, v, x) for x in choices]
        if (
            not 0 <= item["key"] < 4
            or sum(passes) != 1
            or not passes[item["key"]]
            or choices[item["key"]] != value
        ):
            flags.append("Wrong key")
    except (KeyError, IndexError, ValueError, ZeroDivisionError):
        flags.append("Invalid option")
    evidence = item.get("evidence") or {}
    cards = evidence.get("cards", [])
    registered = [card(j) for j in range(len(RULES))]
    if not cards:
        flags.append("Missing reference")
    elif card(i) not in cards or any(c not in registered for c in cards):
        flags.append("Reference mismatch")
    if evidence.get("snapshot") != index().digest:
        flags.append("Stale reference")
    reading = item.get("reading") or {}
    if not reading.get("sufficient", True):
        notes.append("Reader questions sufficiency")
    if reading.get("level") and reading["level"] != item["level"]:
        notes.append("Difficulty disagreement")
    if reading.get("support") and reading["support"] not in stem:
        flags.append("Reader quote unmatched")
    near = None
    if bank:
        near = index().nearest(stem, [b["stem"] for b in bank])
        if any(
            key(i, args) == key(b["rule"], b["args"])
            or words_key(b["stem"]) == words_key(stem)
            for b in bank
        ):
            flags.append("Duplicate")
        elif near["score"] >= 0.985:
            flags.append("Similar wording")
    return dict(
        flags=list(dict.fromkeys(flags)),
        notes=notes,
        substitution=passes,
        witnesses=[fmt(x) for x in answers],
        nearest=near,
    )
