"""Student-surface release checks. Never trust cached validation or model votes."""

import hashlib
import re
from fractions import Fraction

from .calculator import Calculator, parse as expression
from .domain import RULES, identity, proof, read_stem
from .editorial import audit as baseline, canonical
from .engine import parse_option
from .lessons import parse, satisfies, unit


def recover(stem, modern):
    if modern:
        return parse(canonical(stem))
    reading = read_stem(stem)
    if reading and reading[2] == "distance":
        return (*reading[:2], 0)
    return None


def equation(line, method, facts, variant, edition):
    # Most alternate solutions first solve for the direct quantity.
    target = variant if edition and method in (0, 12, 16) else 0
    left, result = line.split(" = ")
    right, label = result.split()
    if len(left) > 240 or label != unit(method, target):
        return False
    code = left.translate(str.maketrans({"×": "*", "÷": "/", "−": "-", "²": "**2"}))
    if not re.fullmatch(r"[0-9.()+*/ -]+", code):
        return False
    value = Calculator().visit(expression(code), {})
    return value == Fraction(right) and satisfies(method, facts, target, value)


def verify(q, bank):
    try:
        checks = baseline(q, bank)
        flags = checks["flags"]
        modern = q.get("pipeline") == 2
        stem = q["stem"]
        digest = hashlib.sha256(stem.encode()).hexdigest()
        if (modern or "read_hash" in q) and q.get("read_hash") != digest:
            flags.append("Wording fingerprint mismatch")
        parsed = recover(stem, modern)
        if not parsed:
            if "Missing condition" not in flags:
                flags.append("Unverified wording")
        else:
            i, args, v = parsed
            if parsed != (q["rule"], tuple(q["args"]), q.get("variant", 0)):
                flags.append("Constraint drift")
            if q["topic"] != identity(i)[0]:
                flags.append("Topic mismatch")
            if q["unit"] != unit(i, v):
                flags.append("Unit mismatch")
            if len(proof(i, args)) != 1:
                flags.append("No unique proof")
            try:
                options = [parse_option(o, unit(i, v)) for o in q["options"]]
                passed = [satisfies(i, args, v, value) for value in options]
                checks["substitution"] = passed
                if len(options) != 4 or len(set(options)) != 4:
                    flags.append("Equivalent options")
                if type(q["key"]) is not int or [
                    k for k, ok in enumerate(passed) if ok
                ] != [q["key"]]:
                    flags.append("Wrong key")
            except (KeyError, ValueError, ArithmeticError):
                flags.append("Invalid option")
            if not equation(q["steps"][1], i, args, v, q.get("edition")):
                flags.append("Calculation mismatch")
            if modern:
                notes = q["option_notes"]
                expected = [k == q["key"] for k in range(4)]
                if [
                    n.strip().casefold() == "correct result" for n in notes
                ] != expected:
                    flags.append("Choice feedback contradicts key")
                if q.get("edition") != 1:
                    flags.append("Refresh explanation and difficulty")
            checks["certificate"] = dict(
                method=RULES[i].name, givens=args, target=v, wording=digest
            )
        if re.search(
            r"\b(?:(?:correct\s+)?(?:answer|result|option|choice)\s*(?:is\b|[:=])\s*(?:option\s*)?[([]?[-+₹]?\s*(?:\d|[A-D]\b)|(?:choose|select|pick)\s+(?:option\s+)?[A-D]\b)",
            q.get("hint", ""),
            re.I,
        ):
            flags.append("Hint reveals an answer")
        checks["flags"] = list(dict.fromkeys(flags))
        return checks
    except (
        LookupError,
        ValueError,
        TypeError,
        ArithmeticError,
        SyntaxError,
        AttributeError,
    ):
        return dict(
            flags=["Unverifiable record"],
            witnesses=[],
            nearest=None,
            notes=[],
            substitution=[],
        )
