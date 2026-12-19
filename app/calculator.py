"""Small, cost-bounded exact arithmetic interpreter. Model text is never executed."""

import ast
import math
import operator
import statistics
import re
from decimal import Decimal
from fractions import Fraction

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}
TEST = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.Gt: operator.gt,
    ast.LtE: operator.le,
    ast.GtE: operator.ge,
}
REDUCE = {"sum": sum, "min": min, "max": max, "len": len}


def bounded(x):
    x = Fraction(x)
    if max(x.numerator.bit_length(), x.denominator.bit_length()) > 512:
        raise ValueError("number too large")
    return x


def integer(x):
    if x.denominator != 1:
        raise ValueError("expected integer")
    return int(x)


def root_of(x):
    root = Fraction(math.isqrt(x.numerator), math.isqrt(x.denominator))
    if root * root != x:
        raise ValueError("inexact root")
    return root


def exact_root(x, degree):
    if degree == 2:
        return root_of(x)

    def radical(v):
        if v < 0 and degree % 2 == 0:
            raise ValueError("negative even root")
        lo, hi = 0, abs(v)
        while lo <= hi:
            m = (lo + hi) // 2
            power = m**degree
            if power == abs(v):
                return m if v >= 0 else -m
            if power < abs(v):
                lo = m + 1
            else:
                hi = m - 1
        raise ValueError("inexact root")

    return Fraction(radical(x.numerator), radical(x.denominator))


class Calculator:
    def __init__(self):
        self.remaining = 250_000

    def tick(self):
        self.remaining -= 1
        if self.remaining < 0:
            raise ValueError("calculation budget exceeded")

    def generate(self, node, env, index=0, observe=None):
        if index == len(node.generators):
            term = self.visit(node.elt, env)
            if observe is not None:
                observe(env, term)
            yield term
            return
        g = node.generators[index]
        if g.is_async or not isinstance(g.target, ast.Name):
            raise ValueError("expected a loop variable")
        if isinstance(g.iter, (ast.List, ast.Tuple, ast.Set)):
            values = [self.visit(a, env) for a in g.iter.elts]
            if isinstance(g.iter, ast.Set):
                values = set(values)
        elif (
            isinstance(g.iter, ast.Call)
            and isinstance(g.iter.func, ast.Name)
            and g.iter.func.id == "range"
            and not g.iter.keywords
            and 1 <= len(g.iter.args) <= 3
        ):
            values = range(*(integer(self.visit(a, env)) for a in g.iter.args))
        elif (
            isinstance(g.iter, ast.Call)
            and isinstance(g.iter.func, ast.Name)
            and g.iter.func.id == "str"
            and len(g.iter.args) == 1
            and not g.iter.keywords
        ):
            # Decimal digit iteration, never arbitrary strings.
            n = integer(self.visit(g.iter.args[0], env))
            if n < 0:
                raise ValueError("expected nonnegative digits")
            values = [int(d) for d in str(n)]
        else:
            raise ValueError("expected range or explicit values")
        if len(values) > 20_000:
            raise ValueError("range too large")
        for v in values:
            self.tick()
            local = {**env, g.target.id: Fraction(v)}
            if all(self.visit(f, local) for f in g.ifs):
                yield from self.generate(node, local, index + 1, observe)

    def visit(self, n, env):
        self.tick()

        def get(a):
            return self.visit(a, env)

        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return bounded(str(n.value))
        if isinstance(n, ast.Name) and n.id in env:
            return env[n.id]
        if isinstance(n, ast.BinOp):
            a, b = get(n.left), get(n.right)
            if type(n.op) in OPS:
                return bounded(OPS[type(n.op)](a, b))
            if (
                isinstance(n.op, ast.Pow)
                and b.numerator == 1
                and 2 <= b.denominator <= 6
            ):
                return exact_root(a, b.denominator)
            if isinstance(n.op, ast.Pow) and abs(b) <= 100:
                return bounded(a ** integer(b))
        if isinstance(n, ast.UnaryOp):
            if isinstance(n.op, ast.USub):
                return -get(n.operand)
            if isinstance(n.op, ast.UAdd):
                return get(n.operand)
            if isinstance(n.op, ast.Not):
                return Fraction(not get(n.operand))
        if isinstance(n, ast.BoolOp):
            return Fraction(
                (all if isinstance(n.op, ast.And) else any)(get(a) for a in n.values)
            )
        if isinstance(n, ast.Compare):
            left = get(n.left)
            for op, other in zip(n.ops, n.comparators):
                right = get(other)
                if type(op) not in TEST:
                    raise ValueError("unknown comparison")
                if not TEST[type(op)](left, right):
                    return Fraction(0)
                left = right
            return Fraction(1)
        if isinstance(n, ast.IfExp):
            return get(n.body if get(n.test) else n.orelse)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and not n.keywords:
            name = n.func.id
            if name == "int" and len(n.args) == 1:
                return bounded(integer(get(n.args[0])))
            if name in ("numerator", "denominator") and len(n.args) == 1:
                return bounded(getattr(get(n.args[0]), name))
            if name == "len" and len(n.args) == 1:
                source = n.args[0]
                if (
                    isinstance(source, ast.Call)
                    and isinstance(source.func, ast.Name)
                    and source.func.id == "set"
                    and len(source.args) == 1
                    and not source.keywords
                ):
                    source = source.args[0]
                    if isinstance(source, (ast.ListComp, ast.GeneratorExp)):
                        return bounded(len(set(self.generate(source, env))))
                    if isinstance(source, (ast.List, ast.Tuple)):
                        return bounded(len({get(n) for n in source.elts}))
                if isinstance(source, ast.SetComp):
                    return bounded(len(set(self.generate(source, env))))
            if name in REDUCE:
                if len(n.args) == 1 and isinstance(
                    n.args[0], (ast.ListComp, ast.GeneratorExp)
                ):
                    values = self.generate(n.args[0], env)
                elif len(n.args) == 1 and isinstance(n.args[0], (ast.Tuple, ast.List)):
                    values = map(get, n.args[0].elts)
                elif len(n.args) > 1 and name in ("min", "max"):
                    values = map(get, n.args)
                else:
                    raise ValueError("expected a sequence")
                if name == "len":
                    return bounded(sum(1 for _ in values))
                if name == "sum":
                    total = Fraction(0)
                    for x in values:
                        total = bounded(total + x)
                    return total
                return bounded(REDUCE[name](values))
            if name in ("mode", "median", "mean", "prod"):
                terms = (
                    n.args[0].elts
                    if len(n.args) == 1 and isinstance(n.args[0], (ast.List, ast.Tuple))
                    else n.args
                )
                values = list(map(get, terms))
                if name == "mode":
                    modes = statistics.multimode(values)
                    if len(modes) != 1:
                        raise ValueError("no unique mode")
                    return modes[0]
                if name == "prod":
                    ans = Fraction(1)
                    for term in values:
                        ans = bounded(ans * term)
                    return ans
                return bounded(
                    (statistics.median if name == "median" else statistics.mean)(values)
                )
            args = list(map(get, n.args))
            if name in ("abs", "floor", "ceil", "sqrt") and len(args) == 1:
                x = args[0]
                if name == "sqrt":
                    return root_of(x)
                return bounded(
                    {"abs": abs, "ceil": math.ceil, "floor": math.floor}[name](x)
                )
            if (
                name in ("gcd", "lcm", "comb", "perm", "factorial")
                and 1 <= len(args) <= 8
            ):
                if name in ("comb", "perm", "factorial") and max(map(abs, args)) > 500:
                    raise ValueError("combinatorics bound")
                return bounded(getattr(math, name)(*map(integer, args)))
        raise ValueError("unsupported arithmetic")


def parse(source):
    # A single equality is also accepted as mathematical notation, only at
    # the root. Never execute assignments or general Python code.
    text = re.sub(r"(?<![<>=!])=(?!=)", "==", source.strip())
    tree = ast.parse(text, mode="eval").body
    for token in ast.walk(tree):
        if isinstance(token, ast.Constant) and type(token.value) is float:
            literal = ast.get_source_segment(text, token)
            # Reconstructing a Fraction from the shortest float spelling must
            # never silently change the supplied decimal, even by one digit.
            if (
                not math.isfinite(token.value)
                or re.search(r"[eE][+-]?\d{4}", literal.replace("_", ""))
                or Decimal(literal) != Decimal(str(token.value))
            ):
                raise ValueError("use an exact fraction for this decimal")
    return tree


def linear(equation):
    """Solve a*x + b = c*x + d using exact rational coefficients."""
    if len(equation.ops) != 1 or not isinstance(equation.ops[0], ast.Eq):
        raise ValueError("one equality required")
    names = {x.id for x in ast.walk(equation) if isinstance(x, ast.Name)}
    if len(names) != 1:
        raise ValueError("one unknown required")
    name = names.pop()

    def coefficients(x):
        if isinstance(x, ast.Constant) and type(x.value) in (float, int):
            return Fraction(0), bounded(str(x.value))
        if isinstance(x, ast.Name) and x.id == name:
            return Fraction(1), Fraction(0)
        if isinstance(x, ast.UnaryOp) and isinstance(x.op, ast.USub):
            m, b = coefficients(x.operand)
            return -m, -b
        if isinstance(x, ast.BinOp):
            m, b = coefficients(x.left)
            n, c = coefficients(x.right)
            if isinstance(x.op, (ast.Add, ast.Sub)):
                op = OPS[type(x.op)]
                return bounded(op(m, n)), bounded(op(b, c))
            if isinstance(x.op, ast.Mult) and not (m and n):
                return bounded(m * c + n * b), bounded(b * c)
            if isinstance(x.op, ast.Div) and not n:
                return bounded(m / c), bounded(b / c)
        raise ValueError("use one linear equation or a finite search")

    a, b = coefficients(equation.left)
    c, d = coefficients(equation.comparators[0])
    if a == c:
        raise ValueError("no unique result")
    return integer(bounded((d - b) / (a - c)))


def calculate(source):
    if not isinstance(source, str) or not 1 <= len(source) <= 400 or "#" in source:
        raise ValueError("invalid expression")
    try:
        root = parse(source)
        if sum(1 for _ in ast.walk(root)) > 150 or isinstance(
            root, (ast.Constant, ast.BoolOp)
        ):
            raise ValueError("show a calculation")
        value = (
            linear(root)
            if isinstance(root, ast.Compare)
            else integer(Calculator().visit(root, {}))
        )
        if abs(value) > 10**9:
            raise ValueError("answer out of bounds")
        return value
    except (TypeError, ArithmeticError, SyntaxError, RecursionError) as exc:
        raise ValueError("invalid arithmetic") from exc


def teaching_steps(expression, value):
    # Reconstruct the numeric steps from the actual tree, never model prose.
    node = parse(expression)
    if isinstance(node, ast.Compare):
        name = next(n.id for n in ast.walk(node) if isinstance(n, ast.Name))
        env = {name: Fraction(value)}
        left = Calculator().visit(node.left, env)
        right = Calculator().visit(node.comparators[0], env)
        if left != right:
            raise ValueError("failed substitution")
        return [f"Substituting {name} = {value} gives {left} on both sides."]
    if any(isinstance(n, ast.comprehension) for n in ast.walk(node)):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in ("min", "max", "sum")
            and len(node.args) == 1
            and isinstance(node.args[0], (ast.ListComp, ast.GeneratorExp))
        ):
            calc = Calculator()
            examples = []
            optimum = None

            def record(env, term):
                nonlocal optimum
                if term == 1 and len(examples) < 4:
                    examples.append(env)
                if node.func.id in ("min", "max") and term == value and optimum is None:
                    optimum = env

            values = list(calc.generate(node.args[0], {}, observe=record))
            names = [g.target.id for g in node.args[0].generators]
            if len(set(names)) != len(names):
                examples, optimum = [], None

            def describe(env):
                return ", ".join(f"{name} = {env[name]}" for name in names)

            if node.func.id in ("min", "max") and values:
                steps = [
                    f"Across {len(values)} feasible cases the values range from {min(values)} to {max(values)}."
                ]
                if optimum and len(describe(optimum)) <= 100:
                    steps.append(
                        f"The {('maximum' if node.func.id == 'max' else 'minimum')} of {value} is attained when {describe(optimum)}."
                    )
                return steps
            if node.func.id == "sum" and all(v in (0, 1) for v in values):
                steps = []
                if examples and len(names) == 1 and len(values) <= 20_000:
                    first = ", ".join(str(e[names[0]]) for e in examples)
                    if len(first) <= 90:
                        steps.append(f"Matching values of {names[0]} include {first}.")
                elif examples and len(describe(examples[0])) <= 100:
                    steps.append("One matching case has " + describe(examples[0]) + ".")
                steps.append(
                    f"Count one for each match. The search gives {value} in total."
                )
                return steps
        return []
    lines = []

    def expand(n):
        if not isinstance(n, (ast.BinOp, ast.Call)):
            return
        for part in ast.iter_child_nodes(n):
            expand(part)
        if n is node or len(lines) >= 4:
            return
        label = ast.unparse(n)
        if len(label) > 70:
            return
        result = Calculator().visit(n, {})
        step = f"{label} = {result}"
        if step not in lines:
            lines.append(step)

    expand(node)
    return lines
