"""Versioned publication copy. Never alter a saved first attempt or a submitted grade."""

import hashlib
import re
from copy import deepcopy
from fractions import Fraction as F

from .author import worked
from .domain import LEVELS, fmt
from .engine import audit as raw_audit
from .engine import generate as draft
from .lessons import FORMS, quantities, satisfies

# Dimensions are properties of the shortest route, independent of the requested
# level, parameter size, model confidence, or the presence of a particular word.
# Each entry lists direct operations, linked intermediate results or interacting
# constraints for the two targets. Keep the reasons visible to reviewers.
ROUTES = [
    (
        (0, "Convert travel time once and include the halt."),
        (0, "Halving the driving time cancels the unchanged wait."),
    ),
    (
        (0, "The closing speed gives the meeting time directly."),
        (1, "Find the meeting time, then apply one vehicle's speed."),
    ),
    (
        (1, "Compare equal distances through their unequal times."),
        (1, "Convert speeds into inverse time weights and normalise."),
    ),
    (
        (1, "Use the head start and relative speed."),
        (1, "Use the lead and relative speed before finding the distance."),
    ),
    (
        (2, "Infer an unknown distance from a stop and two unequal time rates."),
        (2, "Reconstruct the moving time from the average before comparing both legs."),
    ),
    (
        (2, "Solve the same route under two different schedule constraints."),
        (2, "Reconcile both arrival offsets with a common schedule."),
    ),
    (
        (0, "Add the known sugar mass to the original sugar."),
        (0, "The non-sugar mass is unchanged."),
    ),
    (
        (0, "Take a single share of a total."),
        (0, "The difference of the ratio terms is one share of the total."),
    ),
    (
        (1, "Conserve salt, find final mass and take the difference."),
        (1, "Turn the concentration ratio into an added mass fraction."),
    ),
    (
        (1, "Use the concentration difference to recover a batch mass."),
        (2, "Infer both blend weights and isolate one component's contribution."),
    ),
    (
        (1, "Apply the same retention fraction twice."),
        (1, "Use one dilution to find what leaves on the next draw."),
    ),
    (
        (1, "Undo one dilution factor to recover the initial fraction."),
        (2, "Recover a hidden concentration before measuring what left the tank."),
    ),
    ((0, "Apply one discount."), (0, "Apply one discount to the combined price.")),
    (
        (0, "Undo one profit multiplier."),
        (0, "Convert one selling price into its profit share."),
    ),
    (
        (1, "The second rate acts on a smaller base."),
        (1, "Compare overlapping discounts with their sum."),
    ),
    (
        (1, "Combine separate price and volume factors."),
        (1, "Isolate the product of the two rate changes."),
    ),
    (
        (1, "Reverse each sale separately and compare totals."),
        (1, "Undo the two sale multipliers and compare costs."),
    ),
    (
        (2, "Work backwards through profit, commission and a discount."),
        (
            2,
            "Find the list price from a required net profit before finding the discount.",
        ),
    ),
]


def classification(i, v):
    rank, reason = ROUTES[i][v]
    return LEVELS[rank], reason


def copyedit(text):
    # The numeric articles supported by the current finite vocabulary.
    return re.sub(r"\b([Aa]) (?=(?:8|11|18|8\d|8\d\d)\b)", r"\1n ", text)


def canonical(text):
    return re.sub(r"\b([Aa])n (?=\d)", r"\1 ", text)


def lesson(i, args, v, stem):
    lines = worked(i, args, v, stem)
    a, b, c, d = map(F, [*args, *([0] * (4 - len(args)))])
    root = quantities(i, args, 0)[0]
    x = quantities(i, args, v)[0]
    f = fmt
    if not satisfies(i, args, v, x):
        raise ValueError("Independent substitution failed")
    if i == 2:
        lines[0] = (
            f"Choose any one-way distance D. The total time is D/{a} + D/{b} hours, so D cancels when we divide 2D by that time. Faster travel takes less time and gets less weight."
        )
        if v:
            lines[2] = (
                f"The return share is (1/{b}) ÷ (1/{a} + 1/{b}) = {a}/{a + b}. Multiplying by 100 gives {f(x)}%."
            )
    if i == 5:
        lines[0] = (
            f"Going faster saves {b} + {d} = {b + d} minutes because the arrivals straddle the scheduled time. The saving per km is 60/{a} − 60/{c} = {f(60 / a - 60 / c)} min. Divide the time gap by the saving per km."
        )
    if i == 17:
        net = root * (100 - b) * (100 - c) / 10000
        if net != a + a * d / 100:
            raise ValueError("Net receipts do not reconcile")
        lines[0] = (
            f"The net receipt must be {a} × {100 + d}/100 = {f(a * (100 + d) / 100)} rupees. The buyer pays {100 - b}% of the list price. The retailer keeps {100 - c}% of that payment, or {f((100 - b) * (100 - c) / 100)}% of the list price. Divide the required receipt by this fraction."
        )
    if i == 3 and v:
        lines[-1] = (
            "Pitfall — The car travels only during the chase, not during the earlier head start."
        )
    if i == 8 and v:
        lines[2] = (
            f"Of the final {f(a + root)} kg, {f(root)} kg is new water. Its share is 100 × {f(root)} / {f(a + root)} = {f(x)}%."
        )
    if i == 16 and v:
        lines[1] = f"{a} × 100/{100 - c} − {a} × 100/{100 + b} = {f(x)} Rs"
        lines[2] = (
            "The second item cost more because it sold at a loss at the same selling price."
        )
    if i == 0 and v:
        lines[1] = f"60 × {a}/{b} − 60 × {a}/{2 * b} = {f(x)} min"
    if i == 12 and v:
        lines[1] = f"2 × {a} × {b}/100 = {f(x)} Rs"
    # Numeric checks using the recovered base quantity. A separate inverse
    # relation above tests the displayed target, including alternative targets.
    check = [
        lambda: (
            f"The travel time of {f(root - c)} min covers {f(b * (root - c) / 60)} km at {b} km/h."
        ),
        lambda: (
            f"In {f(root / 60)} h the vehicles cover {f(root * b / 60)} km and {f(root * c / 60)} km, together {a} km."
        ),
        lambda: (
            f"At {f(root)} km/h, covering 2 km takes {f(2 / root)} h, exactly 1/{a} + 1/{b} h."
        ),
        lambda: (
            f"The van and car are both {f(c * root / 60)} km from departure after travelling for {f(root + b)} and {f(root)} min respectively."
        ),
        lambda: (
            f"The two legs and the halt take {f(30 * root / a)} + {f(30 * root / b)} + {c} = {f(60 * root / d)} min. The resulting average is {d} km/h."
        ),
        lambda: (
            f"The durations are {f(60 * root / a)} and {f(60 * root / c)} min. Their difference is {b + d} min as required."
        ),
        lambda: (
            f"The {f(root)} kg of sugar plus {f(a + c - root)} kg of other ingredients give {a + c} kg."
        ),
        lambda: (
            f"{f(root)} kg plus {f(c - root)} kg gives {c} kg, with both masses equal to {f(c / (a + b))} kg per ratio part."
        ),
        lambda: (
            f"{c}% of {f(a + root)} kg equals the original {f(a * b / 100)} kg of salt."
        ),
        lambda: (
            f"Sugar from the two batches totals {f((c - root) * a / 100)} + {f(root * b / 100)} = {f(c * d / 100)} kg, exactly {d}% of {c} kg."
        ),
        lambda: (
            f"The two draws remove {b} L and {f(b * (a - b) / a)} L of juice. Adding back the {f(root)} L remaining gives {a} L."
        ),
        lambda: (
            f"After losing {f(b * root / 100)} L, {f(a * c / 100)} L of the original ingredient remains, or {c}% of the tank."
        ),
        lambda: (
            f"Per item, {f(root)} paid plus {f(a - root)} saved restores the {a} rupee list price."
        ),
        lambda: (
            f"The cost of {f(root)} plus {f(root * b / 100)} profit equals the sale price of {a} rupees."
        ),
        lambda: (
            f"The two savings of {f(a * b / 100)} and {f(a * (100 - b) * c / 10000)} rupees plus {f(root)} paid give {a} rupees."
        ),
        lambda: (
            f"The net growth is {a} − {b} − {f(a * b / 100)} = {f(root)} percentage points on a base of 100."
        ),
        lambda: (
            f"At the two stated rates, {f(100 * a / (100 + b))} × {100 + b}/100 and {f(100 * a / (100 - c))} × {100 - c}/100 both give {a} rupees."
        ),
        lambda: (
            f"The buyer pays {f(root * (100 - b) / 100)} rupees. After commission the retailer receives {f(net)} rupees, exactly {f(a * d / 100)} more than cost."
        ),
    ][i]()
    lines.insert(
        -1,
        "Check — " + check.replace("The van and car", "The first vehicle and the car"),
    )
    return lines


def refine(body):
    q = deepcopy(body)
    i, v = q["rule"], q["variant"]
    q["edition"] = 1
    q.setdefault("target_level", q["level"])
    q["level"], q["level_reason"] = classification(i, v)
    q["stem"] = copyedit(q["stem"])
    q["read_hash"] = hashlib.sha256(q["stem"].encode()).hexdigest()
    if q.get("reading", {}).get("support"):
        q["reading"]["support"] = copyedit(q["reading"]["support"])
    q["steps"] = lesson(i, q["args"], v, q["stem"])
    if i == 11:
        noun = next((n for n in FORMS[i][4] if n in q["stem"]), "ingredient")
        q["option_notes"] = [note.replace("syrup", noun) for note in q["option_notes"]]
    return q


def generate(*args, **kwargs):
    body = refine(draft(*args, **kwargs))
    body["checks"] = audit(body, [])
    return body


def audit(body, bank):
    if not body.get("edition"):
        return raw_audit(body, bank)
    i, v, a = body["rule"], body["variant"], body["args"]
    original = canonical(body["stem"])
    copy = dict(
        body,
        stem=original,
        reading=dict(body.get("reading", {})),
        steps=worked(i, a, v, original),
    )
    if copy["reading"].get("support"):
        copy["reading"]["support"] = canonical(copy["reading"]["support"])
    checks = raw_audit(copy, bank)
    if copyedit(original) != body["stem"]:
        checks["flags"].append("Article mismatch")
    if body["steps"] != lesson(i, a, v, body["stem"]):
        checks["flags"].append("Explanation mismatch")
    if classification(i, v) != (body["level"], body["level_reason"]):
        checks["flags"].append("Difficulty mismatch")
    if body["level"] != body["target_level"]:
        checks["notes"].append("Reclassified from " + body["target_level"])
    return checks
