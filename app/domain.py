"""The arithmetic DSL is closed. No dynamic expression evaluation."""

import re
from threading import RLock
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
from random import Random
from string import Formatter

import z3

TOPICS = ["Motion", "Mixtures", "Percentages"]
LEVELS = ["Easy", "Medium", "Hard"]
SOURCES = [
    "3-5-solve-uniform-motion-applications",
    "5-5-solve-mixture-applications-with-systems-of-equations",
    "3-2-solve-percent-applications",
]


def fmt(n):
    n = F(n)
    if n.denominator == 1:
        return str(n)
    if 10000 % n.denominator == 0:
        return f"{float(n):.4f}".rstrip("0").rstrip(".")
    return str(n)


@dataclass(frozen=True)
class Rule:
    name: str
    text: str
    method: str
    trap: str
    unit: str
    examples: tuple

    @property
    def slots(self):
        return [key for _, key, _, _ in Formatter().parse(self.text) if key]

    def render(self, args):
        return self.text.format(**dict(zip(self.slots, map(fmt, args), strict=True)))


RULES = [
    Rule(
        "Journey duration",
        "A vehicle covers {a} km at {b} km/h and then stops for {c} minutes. How many minutes elapse from departure to the end of the stop?",
        "Divide distance by speed to obtain hours. Convert to minutes before adding the stop.",
        "Confusing driving time with total elapsed time.",
        "min",
        ((126, 54, 18), (84, 48, 12), (144, 64, 16), (119, 42, 8)),
    ),
    Rule(
        "Closing speed",
        "Two vehicles start simultaneously from opposite ends of a {a} km road, travelling towards each other at {b} and {c} km/h. After how many minutes do they meet?",
        "When vehicles approach each other, the gap closes at the sum of their speeds.",
        "Subtracting rates as in an overtaking problem.",
        "min",
        ((150, 45, 55), (189, 54, 72), (168, 62, 58), (144, 48, 60)),
    ),
    Rule(
        "Return journey",
        "A vehicle travels out at {a} km/h and returns along the same route at {b} km/h without stopping. What is its average speed over the round trip?",
        "Equal distances weight speed by time. Divide twice the one-way distance by the sum of both travel times.",
        "Taking the arithmetic mean assumes equal driving times.",
        "km/h",
        ((60, 40), (72, 48), (80, 48), (90, 45)),
    ),
    Rule(
        "Delayed pursuit",
        "A van sets out at {a} km/h. After {b} minutes a car leaves the same point on the same road at {c} km/h in pursuit. How many minutes after the car starts does it catch the van?",
        "Compute the van's head start. Divide it by the difference in speeds to find the pursuit time.",
        "Including the initial delay in the requested time.",
        "min",
        ((48, 25, 68), (54, 40, 78), (45, 18, 72), (56, 35, 84)),
    ),
    Rule(
        "Hidden distance",
        "A vehicle travels two legs of equal distance at {a} and {b} km/h respectively. Including a single {c}-minute stop, its average speed is {d} km/h. What is the total distance in km?",
        "Equal lengths require the harmonic mean while moving. Elapsed time includes the pause. Solve the resulting linear equation for the distance.",
        "Equal driving times give a different moving speed.",
        "km",
        ((60, 40, 15, 45), (72, 48, 20, 54), (90, 60, 25, 66), (80, 48, 18, 54)),
    ),
    Rule(
        "Schedule gap",
        "At {a} km/h a driver would arrive {b} minutes late. At {c} km/h the driver would arrive {d} minutes early for the same appointment, leaving at the same time. How long is the route in km?",
        "The difference between the two journey times equals the sum of the early and late margins. Distances match.",
        "Subtracting the early margin from the lateness.",
        "km",
        ((40, 12, 60, 8), (48, 18, 72, 7), (54, 15, 72, 10), (60, 12, 75, 9)),
    ),
    Rule(
        "Dissolved mass",
        "A {a} kg blend contains {b}% sugar by mass. If {c} kg of pure sugar is added without loss, how many kg of sugar are present?",
        "Multiply the original mass by the sugar fraction. Add only the new pure sugar.",
        "Applying the original percentage to the enlarged mass.",
        "kg",
        ((80, 35, 6), (120, 15, 14), (75, 24, 9), (96, 25, 8)),
    ),
    Rule(
        "Ratio split",
        "A blend contains only tea and spices in the mass ratio {a} to {b}. The blend weighs {c} kg. How many kilograms of tea does it contain?",
        "Divide the total mass by the sum of ratio parts. Multiply by the parts of tea.",
        "Using the ratio of tea to spices as a fraction of the whole.",
        "kg",
        ((5, 3, 96), (7, 4, 99), (11, 5, 80), (8, 7, 105)),
    ),
    Rule(
        "Dilution",
        "A {a} kg solution is {b}% salt by mass. How many kg of pure water must be added to make it {c}% salt without removing any solution?",
        "Salt mass stays fixed. Divide this mass by the final concentration to find the new total, then subtract the original mass.",
        "Reporting the final mass instead of the water added.",
        "kg",
        ((48, 25, 15), (60, 32, 24), (84, 30, 18), (96, 15, 12)),
    ),
    Rule(
        "Blending strengths",
        "Two solutions containing {a}% and {b}% sugar by mass are blended to make {c} kg at {d}% sugar. How many kg of the stronger solution are needed?",
        "Write sugar mass as the weak baseline plus the incremental sugar contributed by each kg of stronger solution.",
        "Reversing the weights gives the quantity of the weaker solution.",
        "kg",
        ((10, 40, 90, 20), (15, 45, 120, 35), (12, 32, 150, 20), (18, 48, 75, 36)),
    ),
    Rule(
        "Repeated replacement",
        "A tank contains {a} litres of pure juice. Each time, {b} litres of the well-mixed contents are removed and replaced by water. After two such cycles, how many litres of the original juice remain? Assume additive volumes.",
        "Each cycle retains the same fraction of the juice then present. Apply the retention factor twice.",
        "Treating the second withdrawal as pure juice.",
        "L",
        ((80, 20), (100, 10), (72, 24), (125, 25)),
    ),
    Rule(
        "Reverse concentration",
        "A tank holds {a} litres of a uniform syrup solution. A {b}-litre sample is removed and replaced with water. The mixed solution is now {c}% syrup by volume. What was the original syrup percentage? Assume additive volumes.",
        "The initial concentration was multiplied by the retained volume fraction. Divide the final percentage by that fraction.",
        "Multiplying by the retention factor a second time.",
        "%",
        ((60, 15, 36), (80, 24, 35), (90, 30, 24), (120, 18, 34)),
    ),
    Rule(
        "Marked price",
        "An item marked at Rs {a} sells after a {b}% discount. What is the selling price in rupees?",
        "A discount subtracts a fraction of the marked price. Multiply by the retained percentage.",
        "Giving the discount amount instead of the amount paid.",
        "Rs",
        ((1250, 16), (2400, 18), (1750, 24), (3200, 15)),
    ),
    Rule(
        "Reverse markup",
        "An item sells for Rs {a} at a profit of {b}% on cost. What was its cost in rupees?",
        "Express the sale as a multiple of cost. Invert the profit multiplier.",
        "Subtracting the profit percentage from the selling price uses the wrong base.",
        "Rs",
        ((1260, 20), (1625, 25), (1472, 15), (2250, 20)),
    ),
    Rule(
        "Successive discounts",
        "An item marked at Rs {a} receives successive discounts of {b}% and {c}% on the reduced price. How much is paid in rupees?",
        "Apply both retained fractions in order because the second discount uses a smaller base.",
        "Adding both discount percentages overstates the saving.",
        "Rs",
        ((2500, 20, 12), (3200, 15, 10), (4800, 25, 8), (1250, 12, 15)),
    ),
    Rule(
        "Revenue change",
        "The unit price rises by {a}% while units sold fall by {b}%. By what percentage does revenue rise over its original value?",
        "Revenue equals price times volume. Multiply their growth factors and subtract one to recover the relative change.",
        "Simply subtracting rates ignores their interaction.",
        "%",
        ((25, 12), (40, 20), (30, 15), (50, 25)),
    ),
    Rule(
        "Break-even sale",
        "Two items sell for the same amount, Rs {a} each. The first earns {b}% profit on cost and the second incurs {c}% loss on cost. What is the combined loss in rupees?",
        "Recover both costs independently by inverting their sale multipliers. Compare their sum with total sales.",
        "Averaging profit and loss rates assumes equal costs.",
        "Rs",
        ((1200, 20, 20), (1500, 25, 25), (840, 20, 30), (1800, 20, 25)),
    ),
    Rule(
        "Target margin",
        "A retailer pays Rs {a} for an item. After a discount of {b}% on the marked price and a commission of {c}% on the discounted price, the retailer must earn {d}% on cost. What marked price in rupees achieves this?",
        "Work backwards from the target net receipt through both commission and discount factors.",
        "Adding commission to discount incorrectly treats them as sharing the same base.",
        "Rs",
        ((720, 20, 10, 25), (1140, 20, 5, 20), (1620, 10, 10, 25), (1360, 15, 20, 30)),
    ),
]


def identity(i):
    return TOPICS[i // 6], LEVELS[(i % 6) // 2]


def parameters(i, seed):
    rng = Random(seed)
    args = list(rng.choice(RULES[i].examples))
    # Preserve proportions while varying an extensive quantity.
    index = [0, 0, None, 1, 2, 1, 0, 2, 0, 2, 0, None, 0, 0, 0, None, 0, 0][i]
    if index is not None:
        if i in (3, 4, 5):
            args[index] += rng.randrange(0, 9)
        else:
            args[index] *= rng.choice([1, 2, 3, 4, 5, 6])
    elif i == 2:
        args = list(
            rng.choice(
                [(k * 3, k * 2) for k in range(12, 34)]
                + [(k * 2, k) for k in range(22, 50)]
            )
        )
    elif i == 11:
        args[2] += rng.randrange(0, 12)
    else:
        args = [rng.randrange(25, 56), rng.randrange(9, 19)]
    return args


def solve(i, args):
    a, b, c, d = map(F, [*args, *([0] * (4 - len(args)))])
    if i == 0:
        result, formula = 60 * a / b + c, f"60 × {a}/{b} + {c}"
    if i == 1:
        result, formula = 60 * a / (b + c), f"60 × {a}/({b} + {c})"
    if i == 2:
        result, formula = 2 * a * b / (a + b), f"2 × {a} × {b}/({a} + {b})"
    if i == 3:
        result, formula = a * b / (c - a), f"{a} × {b}/({c} − {a})"
    if i == 4:
        result, formula = (
            (c / 60) / (1 / d - 1 / (2 * a) - 1 / (2 * b)),
            f"({c}/60) ÷ (1/{d} − 1/{2 * a} − 1/{2 * b})",
        )
    if i == 5:
        result, formula = (
            (b + d) / 60 / (1 / a - 1 / c),
            f"(({b} + {d})/60) ÷ (1/{a} − 1/{c})",
        )
    if i == 6:
        result, formula = a * b / 100 + c, f"{a} × {b}/100 + {c}"
    if i == 7:
        result, formula = c * a / (a + b), f"{c} × {a}/({a} + {b})"
    if i == 8:
        result, formula = a * b / c - a, f"{a} × {b}/{c} − {a}"
    if i == 9:
        result, formula = c * (d - a) / (b - a), f"{c} × ({d} − {a})/({b} − {a})"
    if i == 10:
        result, formula = (a - b) ** 2 / a, f"{a} × (1 − {b}/{a})²"
    if i == 11:
        result, formula = c * a / (a - b), f"{c} × {a}/({a} − {b})"
    if i == 12:
        result, formula = a * (100 - b) / 100, f"{a} × {100 - b}/100"
    if i == 13:
        result, formula = a * 100 / (100 + b), f"{a} × 100/{100 + b}"
    if i == 14:
        result, formula = (
            a * (100 - b) * (100 - c) / 10000,
            f"{a} × {100 - b}/100 × {100 - c}/100",
        )
    if i == 15:
        result, formula = (
            (100 + a) * (100 - b) / 100 - 100,
            f"({100 + a} × {100 - b}/100) − 100",
        )
    if i == 16:
        result, formula = (
            a * 100 / (100 + b) + a * 100 / (100 - c) - 2 * a,
            f"{a} × 100/{100 + b} + {a} × 100/{100 - c} − {2 * a}",
        )
    if i == 17:
        result, formula = (
            a * (100 + d) * 100 / ((100 - b) * (100 - c)),
            f"{a} × {100 + d} × 100/({100 - b} × {100 - c})",
        )
    return result, formula


def constraints(i, args, x, relation):
    a, b, c, d = map(z3.RealVal, [*args, *([0] * (4 - len(args)))])
    if i == 0:
        return [b * (x - c) == 60 * a]
    if i == 1:
        return [b * x + c * x == 60 * a]
    if i == 2:
        return [x * (1 / a + 1 / b) == 2]
    if i == 3:
        return [c * x == a * (b + x)]
    if i == 4:
        t, u = z3.Reals("t u")
        cons = [t > 0, u > 0, x == t * a + u * b, x == d * (t + u + c / 60)]
        if relation == "distance":
            cons.append(t * a == u * b)
        if relation == "time":
            cons.append(t == u)
        return cons
    if i == 5:
        return [x / a - b / 60 == x / c + d / 60]
    if i == 6:
        return [(x - c) * 100 == a * b]
    if i == 7:
        return [x * b == (c - x) * a]
    if i == 8:
        return [(a + x) * c == a * b]
    if i == 9:
        return [x * b + (c - x) * a == c * d, x <= c]
    if i == 10:
        return [a * x == (a - b) * a - b * (a - b)]
    if i == 11:
        return [x * (a - b) == a * c, x <= 100]
    if i == 12:
        return [(a - x) * 100 == a * b]
    if i == 13:
        return [(a - x) * 100 == x * b]
    if i == 14:
        return [10000 * x == a * (10000 - 100 * b - 100 * c + b * c)]
    if i == 15:
        return [(x + 100) * 100 == 10000 + 100 * a - 100 * b - a * b]
    if i == 16:
        p, q = z3.Reals("p q")
        return [p + p * b / 100 == a, q - q * c / 100 == a, x == p + q - 2 * a]
    return [x * (1 - b / 100) * (1 - c / 100) - a == a * d / 100]


def rational(value):
    return F(value.numerator_as_long(), value.denominator_as_long())


_solver_lock = RLock()


@lru_cache(maxsize=4096)
def proof(i, args, relation="distance"):
    # Python Z3 shares a native context. Serialize construction and destruction.
    with _solver_lock:
        return _proof(i, args, relation)


def _proof(i, args, relation):
    x = z3.Real("answer")
    solver = z3.Solver()
    solver.set(timeout=1000)
    solver.add(x > 0, *constraints(i, args, x, relation))
    if solver.check() != z3.sat:
        return []
    answer = rational(solver.model()[x])
    solver.add(x != z3.RealVal(str(answer)))
    status = solver.check()
    if status == z3.unknown:
        return []
    if status == z3.unsat:
        return [answer]
    witnesses = [answer, rational(solver.model()[x])]
    if i == 4 and relation == "missing":
        specific = proof(4, args, "distance") + proof(4, args, "time")
        if len(set(specific)) == 2:
            return specific
    return witnesses


def read_stem(stem):
    # Parse the final text in isolation. Only recognized language can pass automatically.
    body = stem.strip()
    body = re.sub(
        r"^(A|The) (delivery truck|truck|bus|car|courier|train|van) (covers|travels) ",
        r"A vehicle \3 ",
        body,
    )
    relation = "distance"
    if "two legs at " in body:
        relation = "missing"
        body = body.replace("two legs at ", "two legs of equal distance at ")
    elif "two legs of equal driving time" in body or "two legs of equal time" in body:
        relation = "time"
        body = re.sub(
            "two legs of equal (driving )?time", "two legs of equal distance", body
        )
    for i, rule in enumerate(RULES):
        pattern = re.sub(r"\\\{[abcd]\\\}", r"([0-9]{1,7})", re.escape(rule.text))
        match = re.fullmatch(pattern, body)
        if match:
            return i, tuple(map(int, match.groups())), relation
    return None
