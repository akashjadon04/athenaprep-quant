"""Presentation policy for supervised experiments. No access to evaluation material."""

import ast
import re
from collections import Counter

from .calculator import Calculator, parse
from .open_math import attempt as original
from .refinery import improve as reconstruct, pretty


def describe(tree):
    """Translate a single range with Python's exclusive upper bound."""
    if (
        isinstance(tree, ast.Call)
        and isinstance(tree.func, ast.Name)
        and tree.func.id == "range"
    ):
        args = [pretty(ast.unparse(t)) for t in tree.args]
        if len(args) == 1:
            args.insert(0, "0")
        step = args[2] if len(args) == 3 else "1"
        return f"from {args[0]} towards {args[1]} (excluded), step {step}"
    return "in " + pretty(ast.unparse(tree))


def walkthrough(expression, answer):
    """Recover the search space and witnesses from the evaluated calculation."""
    node = parse(expression)
    if (
        not isinstance(node, ast.Call)
        or not isinstance(node.func, ast.Name)
        or len(node.args) != 1
    ):
        return []
    aggr = node.func.id
    gen = node.args[0]
    if not isinstance(gen, (ast.GeneratorExp, ast.ListComp)) or aggr not in (
        "sum",
        "len",
        "max",
        "min",
    ):
        return []
    names = [g.target.id for g in gen.generators]
    if len(set(names)) != len(names):
        return []
    instructions = []
    for loop, name in zip(gen.generators, names):
        instructions.append(f"Take {name} {describe(loop.iter)}.")
        for predicate in loop.ifs:
            instructions.append(
                "Keep only cases where "
                + pretty(ast.unparse(predicate)).replace("==", "=")
                + "."
            )
    seen = []

    def collect(env, value):
        seen.append((tuple(str(env[k]) for k in names), value))

    values = list(Calculator().generate(gen, {}, observe=collect))
    if not values:
        return instructions + [f"No cases qualify. The result is {answer}."]
    if aggr in ("max", "min"):
        item = next(args for args, value in seen if value == answer)
        example = ", ".join(f"{name} = {val}" for name, val in zip(names, item))
        which = "greatest" if aggr == "max" else "least"
        return instructions + [
            f"Compare {pretty(ast.unparse(gen.elt))} over {len(values)} feasible cases. The {which} value is {answer}, attained at {example}."
        ]
    if aggr == "len" or all(x in (0, 1) for x in values):
        matches = [args for args, v in seen if aggr == "len" or v]
        if len(matches) != answer:
            raise ValueError("Count could not be reconciled")
        counts = Counter(t[0] for t in matches)
        if not matches:
            return instructions + ["The count is 0."]
        if len(names) > 1 and len(counts) <= 18:
            instructions.append(
                "Group by " + names[0] + " = " + ", ".join(counts) + ", in that order."
            )
            instructions.append(" + ".join(map(str, counts.values())) + f" = {answer}.")
        prefix = "All matches" if len(matches) <= 12 else "First matches"
        show = ", ".join(
            x[0] if len(x) == 1 else "(" + ", ".join(x) + ")" for x in matches[:12]
        )
        return instructions + [
            f"{prefix} for {', '.join(names)} are {show}.",
            f"Count each match once to obtain {answer}.",
        ]
    additions = values
    if len(values) > 20:
        group = (len(values) + 9) // 10
        instructions.append(
            f"Add {pretty(ast.unparse(gen.elt))} in consecutive groups of up to {group} terms."
        )
        additions = [sum(values[i : i + group]) for i in range(0, len(values), group)]
    return instructions + [
        " + ".join(f"({x})" if x < 0 else str(x) for x in additions) + f" = {answer}."
    ]


def presentation(q):
    source = q["calculation"]
    root = parse(source)
    steps = walkthrough(source, q["answer"])
    if steps:
        # Model summaries frequently infer a false shortcut for an enumeration.
        # The constraints and examples describe what the calculator actually did.
        q["steps"] = steps
    elif any(isinstance(n, ast.comprehension) for n in ast.walk(root)):
        q["steps"].insert(1, f"Exact enumeration: {source} = {q['answer']}")
    if "%" in source:
        q["steps"].insert(
            0, "In the calculation, % gives the remainder after division."
        )
    if "//" in source and steps:
        q["steps"].insert(0, "In the calculation, div denotes division rounded down.")
    if not steps:
        method = q["steps"][0].lower() if "%" not in source else q["steps"][1].lower()
        if re.search(
            r"\b(square|cube|double|halve) the (sum|product|difference)", method
        ):
            action = method.split(" the ")[0].split()[-1]
            if action == "square" and not any(
                isinstance(n, ast.BinOp)
                and isinstance(n.op, ast.Pow)
                and isinstance(n.left, ast.BinOp)
                and isinstance(n.left.op, (ast.Add, ast.Sub))
                for n in ast.walk(root)
            ):
                q["flags"].append(
                    "The described squaring step is absent from the calculation."
                )
        if (
            "factorial" in method
            and "factorial" not in source
            and ("divide" in method or "cancel" in method)
        ):
            q["flags"].append(
                "Explain the cancellation before using the simplified product."
            )
    if (
        q["level"] == "Easy"
        and re.search(
            r"\b(recover|reverse|reconstruct|solve for|first find|first calculate|after removing)\b",
            q["reader"]["reason"],
            re.I,
        )
        and not steps
    ):
        q.update(
            level="Medium",
            reason="The reader needs an intermediate quantity or inverse operation before reaching the target.",
        )
    if (
        q["level"] == "Medium"
        and re.search(r"\b(defined by|is defined as|defined as)\b", q["stem"], re.I)
        and not steps
        and q["reader"]["route"].lower() == "formula"
    ):
        q.update(
            level="Easy",
            reason="The question states the rule and requires direct substitution.",
        )
    return q


def improve(brief, seed, model, baseline, trace):
    return presentation(reconstruct(brief, seed, model, baseline, trace))


def attempt(brief, seed, model):
    trace = []
    try:
        baseline = original(brief, seed, model, trace)
    except (SyntaxError, ValueError, ArithmeticError, TypeError, RecursionError):
        baseline = {}
    return improve(brief, seed, model, baseline, trace)
