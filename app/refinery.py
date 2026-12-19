"""Improve free-form drafts without consulting the answer book or the item bank.

An open draft is always an experiment. Arithmetic checks cannot prove that a
natural-language statement was translated faithfully into an expression.
"""

from __future__ import annotations

import ast
import json
import re
from collections import Counter
from random import Random

from .calculator import Calculator, calculate, parse, teaching_steps
from .count_bounds import count_warnings
from .open_math import Plan, Reading, attempt as original, call, classify

REPAIR = (
    "A previous calculation could not be checked. Build a fresh solution from the wording. "
    "Return a single numerical expression. Substitute actual quantities in place of all variables. "
    "If you need intermediate values, put them in the method text only. Do not use named assignments. "
    "Use // only for whole quotients. In a bounded integer search use a single sum, max or min "
    "with range and explicit if clauses, checking all endpoints and restrictions. "
    "Remember that digits can repeat unless the wording forbids it. Avoid rounding"
)


def expand(source):
    """Inline simple, acyclic equations. No statements are evaluated."""
    source = source.strip().replace("×", "*").replace("÷", "/").replace("−", "-")
    if len(source) > 400 or "#" in source:
        raise ValueError("Invalid calculation")
    try:
        return source, calculate(source)
    except ValueError:
        pass
    parts = re.split(r"[;\n]", source)
    if not 2 <= len(parts) <= 8:
        raise ValueError("Provide one calculation or a short chain")
    values = {}
    used = set()
    for i, part in enumerate(parts):
        assign = re.fullmatch(
            r"([A-Za-z][a-zA-Z0-9_]{0,19})\s*=(?!=)\s*(.+)", part.strip()
        )
        if not assign and i != len(parts) - 1:
            raise ValueError("Only intermediate equalities allowed")
        expr = assign[2] if assign else part.strip()
        if not expr or len(expr) > 400:
            raise ValueError("Invalid expression")
        tree = parse(expr)
        if any(
            isinstance(n, (ast.comprehension, ast.Compare, ast.NamedExpr))
            for n in ast.walk(tree)
        ):
            raise ValueError("Only simple scalar substitutions allowed")
        for name in re.findall(r"\b[A-Za-z][a-zA-Z0-9_]*\b", expr):
            if name in values:
                if re.search(rf"\b{name}\s*\(", expr):
                    raise ValueError("Names cannot be called")
                expr = re.sub(rf"\b{name}\b", lambda _: "(" + values[name] + ")", expr)
                used.add(name)
            if len(expr) > 400:
                raise ValueError("Expression length exceeded")
        # Every intermediate quantity must be independently calculable.
        Calculator().visit(parse(expr), {})
        if assign:
            if assign[1] in values:
                raise ValueError("Ambiguous assignment")
            if i < len(parts) - 1:
                values[assign[1]] = expr
    if used != set(values):
        raise ValueError("Unused intermediate")
    return expr, calculate(expr)


def estimate(writer, reader):
    """Use both proposed routes. Shared mistakes remain possible."""
    text = writer.a_question.lower()
    methods = (writer.b_method + " " + reader.a_method).lower()
    expressions = [parse(e) for e in (writer.c_expression, reader.b_expression)]
    nodes = [n for e in expressions for n in ast.walk(e)]
    loops = [n for n in nodes if isinstance(n, ast.comprehension)]
    restrictions = len(
        re.findall(
            r"\b(at least|at most|exactly|strictly|more than|less than|less than or equal|greater than|below|above|"
            r"distinct|different|positive|minimum|maximum|smallest|largest|divisible|excluding|without|must|either|neither)\b|[<>≤≥]",
            text,
        )
    )
    constrained = any(n.ifs for n in loops)
    target = bool(
        re.search(
            r"\b(how many|number of|count|greatest|least possible|largest|maximum|minimum|smallest)\b",
            text,
        )
    )
    if (
        constrained
        and target
        and (
            restrictions >= 2
            or any(
                len(n.generators) > 1
                for n in nodes
                if isinstance(n, (ast.GeneratorExp, ast.ListComp, ast.SetComp))
            )
        )
    ):
        return (
            "Hard",
            "The solution needs a search across interacting conditions. Each feasible case must be counted only once.",
        )
    level, reason = classify(
        reader.d_route, reader.b_expression, reader.a_method, writer.a_question
    )
    # Distinguish direct applications of a known rule from a chain of
    # decisions, even when computing an intermediate reciprocal or percentage.
    if (
        not loops
        and not any(isinstance(e, ast.Compare) for e in expressions)
        and (
            re.search(r"\b(celsius|fahrenheit)\b", text)
            or (
                "probability" in text
                and re.search(r"\b(one|a single|1)\b", text)
                and "without replacement" not in text
            )
            or (
                "compound" in text and "annually" in text and "rate changes" not in text
            )
        )
        and not re.search(
            r"\b(given that|provided that|conditional|twice|second draw)\b", text
        )
    ):
        return (
            "Easy",
            "The standard relationship applies directly to the quantities supplied.",
        )
    if level == "Hard":
        return level, reason
    if constrained and (
        re.search(
            r"\b(each possible|enumerat\w+|all possible|case by case|iterate|overlap|feasible)\b",
            methods,
        )
        or (target and restrictions and re.search(r"\b(and|but|or|both|whose)\b", text))
    ):
        return (
            "Hard",
            "A candidate must satisfy a combination of restrictions before it can contribute to the answer.",
        )
    if any(isinstance(e, ast.Compare) for e in expressions):
        return (
            "Medium",
            "An unstated quantity must be isolated and checked by substitution.",
        )
    if (
        not constrained
        and reader.d_route.lower().startswith("formula")
        and re.search(
            r"\b(identity|directly|standard formula|definition|formula for|by definition)\b",
            methods,
        )
        and not re.search(
            r"\b(remaining|balance|difference between|originally|before|after|then)\b",
            text,
        )
    ):
        return (
            "Easy",
            "The required inputs are supplied for a standard direct relationship.",
        )
    if (
        level == "Easy"
        and sum(isinstance(n, ast.BinOp) for n in nodes) >= 3
        and (
            re.search(
                r"\b(then|after that|before|remaining|substitute|initially|first determine|first find|first calculate)\b",
                methods,
            )
            or re.search(
                r"\b(original|after|before|remaining|combined|left|balance|total cost)\b",
                text,
            )
        )
    ):
        return (
            "Medium",
            "A derived quantity is used in the next operation. The size of the numbers does not determine the level.",
        )
    return level, reason


def pretty(source):
    return (
        source.replace("**", "^")
        .replace("*", " × ")
        .replace("//", " div ")
        .replace("==", "=")
        .replace(">=", "≥")
        .replace("<=", "≤")
        .replace("!=", "≠")
    )


def explain(source, answer):
    """Derive intermediate results and auditable witnesses from the exact tree."""
    root = parse(source)
    lines = []
    if "//" in source and not any(
        isinstance(n, ast.comprehension) for n in ast.walk(root)
    ):
        lines.append("Here div means divide and round down to the nearest integer.")
    base = teaching_steps(source, answer)
    if isinstance(root, ast.Compare):
        lines.append(pretty(source))
        return lines + base
    if any(isinstance(n, ast.comprehension) for n in ast.walk(root)):
        if (
            isinstance(root, ast.Call)
            and isinstance(root.func, ast.Name)
            and len(root.args) == 1
            and isinstance(root.args[0], (ast.GeneratorExp, ast.ListComp))
        ):
            gen = root.args[0]
            names = [g.target.id for g in gen.generators]
            example = []
            counts = Counter()

            def record(env, value):
                if value:
                    counts[env[names[0]]] += 1
                    if len(example) < 8:
                        example.append(tuple(env[k] for k in names))

            terms = list(Calculator().generate(gen, {}, observe=record))
            if (
                root.func.id == "sum"
                and all(v in (0, 1) for v in terms)
                and len(set(names)) == len(names)
            ):
                if len(names) == 1 and example:
                    sample = ", ".join(str(v[0]) for v in example)
                    if len(sample) < 120:
                        lines.append(
                            (
                                "All matches"
                                if len(example) == answer
                                else "First matches"
                            )
                            + f" for {names[0]} are {sample}."
                        )
                elif 0 < len(counts) <= 10:
                    pieces = " + ".join(map(str, counts.values()))
                    labels = ", ".join(map(str, counts.keys()))
                    if len(labels) < 100:
                        lines.extend(
                            [
                                f"Group the matches by {names[0]} = {labels}, in that order.",
                                f"Adding the group counts gives {pieces} = {answer}.",
                            ]
                        )
                if answer == 0:
                    lines.append("No candidate met every condition.")
                return lines + [f"The number of matching cases is {answer}."]
            if root.func.id == "sum" and 1 < len(terms) <= 15:
                totals = " + ".join(str(t) for t in terms)
                if len(totals) < 120:
                    lines.append(f"Adding the contributions gives {totals} = {answer}.")
        return lines + base + [f"The calculation gives {answer}."]
    for s in base:
        if len(s) < 120:
            lines.append(pretty(s))
    lines.append(f"{pretty(ast.unparse(root))} = {answer}")
    if isinstance(root, ast.BinOp) and isinstance(
        root.op, (ast.Mult, ast.Div, ast.Sub, ast.Add)
    ):
        left = Calculator().visit(root.left, {})
        right = Calculator().visit(root.right, {})
        if isinstance(root.op, ast.Div):
            lines.append(f"Check by multiplying back. {answer} × {right} = {left}.")
        elif isinstance(root.op, ast.Sub):
            lines.append(f"Add the removed quantity back. {answer} + {right} = {left}.")
        elif isinstance(root.op, ast.Add):
            lines.append(f"Check the sum. {answer} − ({right}) = {left}.")
        elif right:
            lines.append(f"Check by dividing back. {answer} ÷ ({right}) = {left}.")
    return list(dict.fromkeys(lines))


def validated(role, obj, text):
    writer = role == "writer"
    if writer:

        def numbers(t):
            return Counter(re.findall(r"\d+", re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)))

        if (
            not obj.a_question.endswith("?")
            or numbers(text) - numbers(obj.a_question)
            or re.search(
                r"\b(ask for|answer is|solution:|ask how)\b", obj.a_question, re.I
            )
        ):
            raise ValueError("The question must preserve the givens and target")
    method = obj.b_method if writer else obj.a_method
    if len(re.findall(r"\b[a-zA-Z]{2,}\b", method)) < 5 or "range(" in method:
        raise ValueError("Missing reasoning")
    expr, result = expand(obj.c_expression if writer else obj.b_expression)
    if writer:
        obj.c_expression = expr
    else:
        obj.b_expression = expr
    return obj, result


def improve(brief, seed, model, baseline, trace):
    """Both live and paired evaluation use this same function. No grading data."""

    def stage(role, text):
        cls = Plan if role == "writer" else Reading
        candidates = [
            t
            for t in trace
            if t["role"] == role
            and t["prompt"].endswith("\n" + json.dumps(text, ensure_ascii=False))
        ]
        for t in candidates if role == "reader" else reversed(candidates):
            if t.get("done") == "length":
                continue
            try:
                obj = cls.model_validate_json(t["response"])
                if t.get("projection"):
                    if role == "writer":
                        obj.c_expression = t["projection"]
                    else:
                        obj.b_expression = t["projection"]
                return validated(role, obj, text)
            except (
                ValueError,
                ArithmeticError,
                SyntaxError,
                TypeError,
                RecursionError,
            ):
                continue
        for k in range(2):
            try:
                obj = call(
                    role,
                    text,
                    model,
                    seed + (20 if role == "writer" else 30) + k,
                    trace,
                    REPAIR,
                )
                return validated(role, obj, text)
            except (
                ValueError,
                ArithmeticError,
                SyntaxError,
                TypeError,
                RecursionError,
            ):
                if k:
                    raise ValueError("No checkable " + role + " calculation") from None

    writer, a = stage("writer", brief)
    reader, b = stage("reader", writer.a_question)
    flags = list(baseline.get("flags", []))
    if any(ord(char) < 32 and char not in "\r\n\t" for char in writer.a_question):
        raise ValueError("Unsupported control characters")
    if (
        "answer" not in baseline
        and re.search(
            r"\b(non[- ]?consecutive|no two|not adjacent|avoid|exclude|forbidden)\b",
            writer.a_question,
            re.IGNORECASE,
        )
        and all(
            re.fullmatch(r"(?:comb|perm)\(\s*\d+\s*,\s*\d+\s*\)", e)
            for e in (writer.c_expression, reader.b_expression)
        )
    ):
        flags.append("Unrestricted counting formula. Check exclusions.")
    if a != b and not any("Different answers" in f for f in flags):
        flags.append(
            f"Different answers. The writer found {a} and the separate reading gave {b}."
        )
    if not reader.c_unique:
        flags.append("Check missing condition: " + reader.c_missing)
    flags.extend(count_warnings(writer.a_question, a))
    if "answer" in baseline and (
        a != baseline["answer"] or b != baseline["reader"]["answer"]
    ):
        flags.append(
            "Two interpretations of the same calculation gave different results."
        )
    pool = [*writer.d_distractors, *(a + i for i in (-1, 1, -2, 2, -3, 3))]
    options = [
        a,
        *list(
            dict.fromkeys(
                d for d in pool if d != a and abs(d) <= 10**9 and (a < 0 or d >= 0)
            )
        )[:3],
    ]
    if len(options) != 4:
        raise ValueError("Four choices required")
    Random(seed).shuffle(options)
    level, reason = estimate(writer, reader)
    return dict(
        stem=writer.a_question,
        answer=a,
        key=options.index(a),
        options=options,
        proposed=writer.d_distractors,
        level=level,
        reason=reason,
        steps=[writer.b_method, *explain(writer.c_expression, a)],
        calculation=writer.c_expression,
        reader=dict(
            answer=b,
            unique=reader.c_unique,
            route=reader.d_route,
            reason=reader.a_method,
            solution=reader.a_method + " " + " ".join(explain(reader.b_expression, b)),
            calculation=reader.b_expression,
        ),
        flags=list(dict.fromkeys(flags)),
        model=model,
        seed=seed,
        trace=trace,
        review_required=True,
    )


def attempt(brief, seed, model):
    trace = []
    try:
        baseline = original(brief, seed, model, trace)
    except ValueError:
        baseline = {}
    return improve(brief, seed, model, baseline, trace)
