"""Small, cost-bounded exact arithmetic interpreter. Model text is never executed."""

import ast
import math
import operator
import statistics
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


class Calculator:
    def __init__(self):
        self.remaining = 250_000

    def tick(self):
        self.remaining -= 1
        if self.remaining < 0:
            raise ValueError("calculation budget exceeded")

    def generate(self, node, env, index=0):
        if index == len(node.generators):
            yield self.visit(node.elt, env)
            return
        g = node.generators[index]
        if (
            g.is_async
            or not isinstance(g.target, ast.Name)
            or not isinstance(g.iter, ast.Call)
            or not isinstance(g.iter.func, ast.Name)
            or g.iter.func.id != "range"
            or g.iter.keywords
            or not 1 <= len(g.iter.args) <= 3
        ):
            raise ValueError("expected a range")
        nums = [integer(self.visit(a, env)) for a in g.iter.args]
        values = range(*nums)
        if len(values) > 20_000:
            raise ValueError("range too large")
        for v in values:
            self.tick()
            local = {**env, g.target.id: Fraction(v)}
            if all(self.visit(f, local) for f in g.ifs):
                yield from self.generate(node, local, index + 1)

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
            if isinstance(n.op, ast.Pow) and b == Fraction(1, 2):
                return root_of(a)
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


def calculate(source):
    if not isinstance(source, str) or not 1 <= len(source) <= 400 or "#" in source:
        raise ValueError("invalid expression")
    try:
        root = ast.parse(source.strip(), mode="eval").body
        if sum(1 for _ in ast.walk(root)) > 150 or isinstance(
            root, (ast.Constant, ast.Compare, ast.BoolOp)
        ):
            raise ValueError("show a calculation")
        value = integer(Calculator().visit(root, {}))
        if abs(value) > 10**9:
            raise ValueError("answer out of bounds")
        return value
    except (TypeError, ArithmeticError, SyntaxError, RecursionError) as exc:
        raise ValueError("invalid arithmetic") from exc
