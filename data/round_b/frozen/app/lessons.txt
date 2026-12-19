"""Question forms, alternate targets, exact intermediate steps and counterchecks.

The author selects a context, quantities and a teaching point. Numerical conditions
are rendered once. Parsing a student copy never consults the original quantities.
"""

import re
from fractions import Fraction as F
from functools import lru_cache
from random import Random
from string import Formatter
from .domain import RULES, solve, fmt

# Fixed facts, primary target, transfer target, transfer unit, allowed contexts.
FORMS = [
    (
        "A {noun} from {name} Logistics covers {a} km at a constant {b} km/h and then waits for {c} minutes.",
        "How many minutes pass between departure and the end of the wait?",
        "How many minutes less would the trip take if the speed doubled and the wait stayed the same?",
        "min",
        ("van", "truck", "minibus"),
    ),
    (
        "Two {noun} leave opposite ends of a {a} km route near {name} at the same time. They travel towards each other at constant speeds of {b} and {c} km/h.",
        "How many minutes after departure do they meet?",
        "How many kilometres has the slower one covered when they meet?",
        "km",
        ("buses", "trains", "cars"),
    ),
    (
        "A {noun} leaves {name} at {a} km/h and returns along the same route at {b} km/h. There are no stops and each speed is constant.",
        "What is the average speed for the round trip in km/h?",
        "What percentage of the total travel time is spent on the return leg?",
        "%",
        ("delivery van", "tour bus", "taxi"),
    ),
    (
        "A {noun} leaves {name} at {a} km/h. Exactly {b} minutes later, a car leaves the same point in the same direction at {c} km/h. Both maintain their speeds on the same road.",
        "How many minutes after the car starts does it catch up?",
        "How far from the starting point, in km, does the car catch up?",
        "km",
        ("truck", "coach", "van"),
    ),
    (
        "A {noun} based in {name} travels two legs of equal distance at {a} and {b} km/h respectively. Including a single {c}-minute halt, the overall average speed is {d} km/h.",
        "Find the total distance in km.",
        "How many more minutes does the slower leg take than the faster leg, excluding the halt?",
        "min",
        ("tour bus", "shuttle", "taxi"),
    ),
    (
        "A {noun} must reach {name} at a fixed time. For the same departure time and route, travelling at {a} km/h makes it {b} minutes late, while travelling at {c} km/h makes it {d} minutes early. There are no stops.",
        "Find the length of the route in km.",
        "How many minutes are available between departure and the scheduled arrival?",
        "min",
        ("coach", "train", "delivery van"),
    ),
    (
        "At {name} Foods, a {a} kg batch of {noun} contains {b}% sugar by mass. A further {c} kg of pure sugar is mixed in without loss.",
        "How many kg of sugar are in the final batch?",
        "How many kg of the final batch are ingredients other than sugar?",
        "kg",
        ("jam", "syrup", "fruit concentrate"),
    ),
    (
        "At {name} Blends a batch contains only {noun} and spices in the mass ratio {a} to {b}, respectively. Its total mass is {c} kg.",
        "How many kg of {noun} are in the batch?",
        "By how many kg does the mass of {noun} exceed the mass of spices?",
        "kg",
        ("tea", "rice", "flour"),
    ),
    (
        "At {name} Labs a {a} kg batch of {noun} is {b}% salt by mass. Pure water is added until the concentration falls to {c}% salt by mass. Nothing is removed.",
        "How many kg of water are added?",
        "What percentage of the final mass is the newly added water?",
        "%",
        ("brine", "saline solution", "salt solution"),
    ),
    (
        "At {name} Foods, two batches of {noun} contain {a}% and {b}% sugar by mass. Only these batches are mixed to obtain {c} kg of a blend with {d}% sugar by mass.",
        "How many kg are taken from the stronger batch?",
        "How many kg of sugar does the weaker batch contribute to the blend?",
        "kg",
        ("syrup", "fruit puree", "nectar"),
    ),
    (
        "At {name} Foods a tank holds {a} litres of pure {noun}. In each of two cycles, {b} litres of the thoroughly mixed contents are removed and replaced with the same volume of water. Assume additive volumes.",
        "How many litres of the original juice remain after both cycles?",
        "How many litres of the original juice leave the tank in the second withdrawal alone?",
        "L",
        ("mango juice", "apple juice", "grape juice"),
    ),
    (
        "At {name} Labs a tank contains {a} litres of a uniform mixture of {noun} and water. A {b}-litre sample is removed and replaced with an equal volume of pure water. The result contains {c}% {noun} by volume. Assume additive volumes.",
        "What was the original percentage of {noun} by volume?",
        "How many litres of {noun} were lost in the withdrawn sample?",
        "L",
        ("syrup", "concentrate", "juice"),
    ),
    (
        "At {name} Stores a {noun} has a marked price of Rs {a}. The store offers a {b}% discount on this price.",
        "How many rupees does the customer pay?",
        "How many rupees does a customer save by buying a pair at this discount instead of at the marked price?",
        "Rs",
        ("lamp", "chair", "backpack"),
    ),
    (
        "At {name} Stores a {noun} sells for Rs {a} at a profit of {b}% on its cost price.",
        "What was the cost price in rupees?",
        "How many rupees of profit did the store make?",
        "Rs",
        ("watch", "stool", "jacket"),
    ),
    (
        "At {name} Stores a {noun} is marked at Rs {a}. The shop first discounts the marked price by {b}% and then takes {c}% off the reduced price.",
        "What is the final price in rupees?",
        "How many rupees more would the buyer save with a single discount equal to the sum of the two rates on the marked price?",
        "Rs",
        ("suitcase", "desk", "speaker"),
    ),
    (
        "At {name} Stores the unit price of a {noun} rises by {a}% while the number of units sold falls by {b}%.",
        "By what percentage does revenue from this product rise over its original value?",
        "By how many percentage points does the actual revenue growth fall short of the simple difference between the price rise and the volume fall?",
        "percentage points",
        ("notebook", "pen", "scarf"),
    ),
    (
        "At {name} Stores two different {noun} sell for Rs {a} each. The first sale earns {b}% profit on its cost and the second incurs {c}% loss on its cost.",
        "What is the combined loss in rupees?",
        "By how many rupees does the cost of the second item exceed that of the first?",
        "Rs",
        ("watches", "suitcases", "chairs"),
    ),
    (
        "At {name} Stores a {noun} costs the retailer Rs {a}. A buyer gets {b}% off the marked price. The retailer pays a commission of {c}% of what the buyer pays. After commission the required profit is {d}% of cost.",
        "What marked price in rupees achieves this profit?",
        "How many rupees must be taken off the marked price as the buyer's discount to achieve this profit?",
        "Rs",
        ("desk", "watch", "bicycle"),
    ),
]


def render(i, args, variant, name, noun):
    lead, first, second, _, allowed = FORMS[i]
    if noun not in allowed or not re.fullmatch(r"[A-Z][a-z]{2,18}", name):
        raise ValueError("Invalid context")
    return (lead + " " + (first, second)[variant]).format(
        name=name, noun=noun, **dict(zip("abcd", args))
    )


@lru_cache
def patterns():
    formlist = []
    for i, (lead, first, second, _, allowed) in enumerate(FORMS):
        for v, target in enumerate((first, second)):
            pieces = []
            seen = set()
            for literal, key, _, _ in Formatter().parse(lead + " " + target):
                pieces.append(re.escape(literal))
                if not key:
                    continue
                if key in seen:
                    pieces.append("(?P=" + key + ")")
                    continue
                rx = {
                    "name": "[A-Z][a-z]{2,18}",
                    "noun": "|".join(map(re.escape, allowed)),
                }.get(key, "[1-9][0-9]{0,6}")
                pieces.append("(?P<" + key + ">" + rx + ")")
                seen.add(key)
            formlist.append((i, v, re.compile("".join(pieces))))
    return formlist


def parse(stem):
    for i, v, pattern in patterns():
        m = pattern.fullmatch(stem.strip())
        if m:
            return i, tuple(int(m[k]) for k in "abcd" if k in m.groupdict()), v
    return None


def sample(i, seed):
    rng = Random(seed)
    pick = rng.choice
    r = rng.randint
    if i == 0:
        speed = pick([36, 42, 45, 48, 54, 60, 66, 72, 78, 84])
        return [speed * r(3, 14) // 3, speed, r(6, 33)]
    if i == 1:
        b, c = sorted(rng.sample(range(32, 93, 4), 2))
        return [(b + c) * r(2, 15) // 2, b, c]
    if i == 2:
        a, b = pick([(3, 2), (5, 3), (7, 3), (3, 1), (2, 1), (5, 4)])
        k = r(10, 100 // a)
        return [a * k, b * k]
    if i == 3:
        a = r(8, 14) * 4
        diff = pick([12, 16, 20, 24, 28, 32])
        return [a, diff // 4 * r(2, 7), a + diff]
    if i == 4:
        a, b, d = pick(
            [
                (60, 40, 45),
                (72, 48, 54),
                (80, 48, 54),
                (90, 60, 66),
                (84, 60, 63),
                (96, 64, 72),
                (75, 50, 56),
                (60, 45, 48),
            ]
        )
        return [a, b, r(8, 36), d]
    if i == 5:
        a, b = sorted(rng.sample(range(36, 91, 6), 2))
        return [a, r(5, 31), b, r(5, 32)]
    if i == 6:
        return [r(3, 18) * 10, r(3, 18) * 2, r(3, 24)]
    if i == 7:
        a, b = pick(
            [(5, 2), (5, 3), (7, 4), (9, 5), (11, 3), (8, 5), (13, 7), (7, 3), (4, 3)]
        )
        return [a, b, (a + b) * r(5, 32)]
    if i == 8:
        b, c = pick(
            [
                (18, 12),
                (12, 8),
                (25, 20),
                (24, 16),
                (20, 15),
                (20, 12),
                (15, 12),
                (16, 10),
                (24, 15),
            ]
        )
        return [r(4, 42) * 6, b, c]
    if i == 9:
        a = r(2, 10) * 2
        gap = pick([15, 20, 25, 30, 35])
        return [a, a + gap, r(6, 44) * 5, a + (gap // 5) * pick([1, 2, 3, 4])]
    if i == 10:
        m = pick([3, 4, 5, 6, 8, 10])
        k = r(2, 8) * m
        return [k * m, k]
    if i == 11:
        m = pick([3, 4, 5, 6, 8, 10])
        k = r(4, 25)
        return [k * m, k, (m - 1) * r(3, 80 // m)]
    if i == 12:
        return [r(11, 88) * 50, r(2, 15) * 2]
    if i == 13:
        b = pick([10, 12, 15, 16, 18, 20, 24, 25, 28, 30])
        return [(100 + b) * r(7, 36), b]
    if i == 14:
        b, c = rng.sample([5, 10, 15, 20, 25, 30], 2)
        return [400 * r(4, 23), b, c]
    if i == 15:
        return [r(25, 48), r(8, 18)]
    if i == 16:
        b, c = pick([(20, 25), (20, 20), (25, 25), (12, 20), (15, 25), (20, 28)])
        import math

        return [math.lcm(100 + b, 100 - c) * r(3, 10), b, c]
    b, c, d = pick(
        [(20, 5, 20), (20, 10, 25), (15, 20, 20), (25, 10, 20), (10, 15, 25)]
    )
    return [(100 - b) * (100 - c) * r(1, 4) // 4, b, c, d]


def target(i, args, v, root):
    if not v:
        return root
    a, b, c, d = map(F, [*args, *([0] * (4 - len(args)))])
    return [
        lambda: (root - c) / 2,
        lambda: root * min(b, c) / 60,
        lambda: root * 50 / b,
        lambda: root * c / 60,
        lambda: 30 * root * abs(1 / b - 1 / a),
        lambda: 60 * root / a - b,
        lambda: a + c - root,
        lambda: 2 * root - c,
        lambda: 100 * root / (a + root),
        lambda: (c - root) * a / 100,
        lambda: a - b - root,
        lambda: root * b / 100,
        lambda: 2 * (a - root),
        lambda: a - root,
        lambda: root - a * (100 - b - c) / 100,
        lambda: a - b - root,
        lambda: root + 2 * a - 2 * a * 100 / (100 + b),
        lambda: root * b / 100,
    ][i]()


def unit(i, v):
    return FORMS[i][3] if v else RULES[i].unit


# Recompute an answer from a student option by substitution in a separate
# conservation equation. No answer, target() value or solution steps as inputs.
def satisfies(i, args, v, x):
    a, b, c, d = map(F, [*args, *([0] * (4 - len(args)))])
    x = F(x)
    if not v:
        return [
            lambda: b * (x - c) == 60 * a,
            lambda: (b + c) * x == 60 * a,
            lambda: x * (a + b) == 2 * a * b,
            lambda: a * (x + b) == c * x,
            lambda: x / d == x / (2 * a) + x / (2 * b) + c / 60,
            lambda: 60 * x / c + d == 60 * x / a - b,
            lambda: (x - c) * 100 == a * b,
            lambda: x * b == (c - x) * a,
            lambda: (a + x) * c == a * b,
            lambda: x * b + (c - x) * a == c * d,
            lambda: a * (a - b - x) == b * (a - b),
            lambda: x * (a - b) == a * c,
            lambda: 100 * (a - x) == a * b,
            lambda: x * b == 100 * (a - x),
            lambda: 10000 * x == a * (100 - b) * (100 - c),
            lambda: 100 * (100 + x) == (100 + a) * (100 - b),
            lambda: x + 2 * a == 100 * a / (100 + b) + 100 * a / (100 - c),
            lambda: x * (100 - b) * (100 - c) == 100 * a * (100 + d),
        ][i]()
    return [
        lambda: b * x == 30 * a,
        lambda: x * (b + c) == a * min(b, c),
        lambda: x * b == (100 - x) * a,
        lambda: 60 * x / a == 60 * x / c + b,
        lambda: x * (2 * a * b - d * (a + b)) == c * d * abs(a - b),
        lambda: a * (x + b) == c * (x - d),
        lambda: 100 * x == a * (100 - b),
        lambda: (c + x) * b == (c - x) * a,
        lambda: (100 - x) * b == 100 * c,
        lambda: x * 100 * (b - a) == a * c * (b - d),
        lambda: a * x == b * (a - b),
        lambda: x * (a - b) * 100 == b * c * a,
        lambda: 50 * x == a * b,
        lambda: 100 * x == (a - x) * b,
        lambda: x * 10000 == a * b * c,
        lambda: x * 100 == a * b,
        lambda: x * (100 + b) * (100 - c) == 100 * a * (b + c),
        lambda: x * (100 - b) * (100 - c) == a * (100 + d) * b,
    ][i]()


def quantities(i, args, v):
    a, b, c, d = map(F, [*args, *([0] * (4 - len(args)))])
    root, formula = solve(i, args)
    value = target(i, args, v, root)
    u = unit(i, v)
    f = fmt
    # Each intermediate line states the invariant or base used in the calculation.
    why = [
        lambda: (
            f"At {b} km/h the driving time is {f(60 * a / b)} minutes. The wait adds {c} minutes to the clock."
        ),
        lambda: (
            f"The vehicles close {b + c} km of the gap per hour. Covering {a} km therefore takes {f(a / (b + c))} hours."
        ),
        lambda: (
            f"Take {a * b} km each way. The outward leg takes {b} hours and the return takes {a} hours. The total distance is {2 * a * b} km."
        ),
        lambda: (
            f"The lead is {f(a * b / 60)} km when the car leaves. It closes that gap at {c - a} km/h."
        ),
        lambda: (
            f"Let D be the total km. Moving time is D/{2 * a} + D/{2 * b} hours. Total time D/{d} includes {c}/60 hours at rest. Subtract moving time and solve for D."
        ),
        lambda: (
            f"The faster trip saves {b + d} minutes. One km saves {f(60 / a - 60 / c)} minutes. Divide the time saved by the saving per km."
        ),
        lambda: (
            f"Initially there are {f(a * b / 100)} kg of sugar. The addition contributes exactly {c} kg more."
        ),
        lambda: (
            f"There are {a + b} parts of {f(c / (a + b))} kg each. The first ingredient accounts for {a} parts."
        ),
        lambda: (
            f"The salt mass stays at {f(a * b / 100)} kg. At {c}% salt the final mass must be {f(a * b / c)} kg. Subtract {a} kg."
        ),
        lambda: (
            f"Using only the weaker solution would supply {f(c * a / 100)} kg of sugar. The deficit is {f(c * (d - a) / 100)} kg. Each kg switched to the stronger batch adds {f((b - a) / 100)} kg of sugar."
        ),
        lambda: (
            f"Each withdrawal leaves a fraction {f((a - b) / a)} of the juice then present. The first leaves {a - b} L. Apply the same factor once more."
        ),
        lambda: (
            f"The sample removes {f(b / a)} of the original syrup. The final volume is unchanged, so {c}% equals {f((a - b) / a)} of the initial concentration."
        ),
        lambda: (
            f"The saving is {f(a * b / 100)} rupees on a base of {a}. Retain {100 - b}% to get the selling price."
        ),
        lambda: (
            f"The selling price is {100 + b}% of cost. Divide {a} by {f(1 + b / 100)} to undo the markup."
        ),
        lambda: (
            f"After the first discount the price is {f(a * (100 - b) / 100)} rupees. The second saving is {f(a * (100 - b) * c / 10000)} rupees on that smaller base."
        ),
        lambda: (
            f"Use an initial revenue index of 100. The price factor is {f(1 + a / 100)} and the volume factor is {f(1 - b / 100)}. Their product gives a new index of {f(100 + root)}."
        ),
        lambda: (
            f"Divide each selling price by its own multiplier. The costs are {f(a * 100 / (100 + b))} and {f(a * 100 / (100 - c))} rupees. Receipts total {2 * a} rupees."
        ),
        lambda: (
            f"The net receipt must be {f(a * (100 + d) / 100)} rupees. After the discount and commission the retailer keeps {f((100 - b) * (100 - c) / 100)}% of the marked price."
        ),
    ][i]()
    follow = (
        [
            lambda: (
                f"Doubling speed halves driving time. The saving is half of {f(root - c)} minutes."
            ),
            lambda: f"The slower vehicle covers {min(b, c)} times {f(root / 60)} km.",
            lambda: (
                f"The return takes {a} of the {a + b} hours in the example. Multiply that fraction by 100."
            ),
            lambda: f"Multiply the car's {c} km/h by {f(root / 60)} hours.",
            lambda: (
                f"Each leg is {f(root / 2)} km. The two driving times are {f(30 * root / a)} and {f(30 * root / b)} minutes. Take the difference."
            ),
            lambda: (
                f"The slow journey takes {f(60 * root / a)} minutes. Remove its {b} minutes of lateness."
            ),
            lambda: (
                f"Subtract the sugar mass from {a + c} kg. The non-sugar mass never changed."
            ),
            lambda: (
                f"The spices weigh {f(c - root)} kg. Subtract that quantity from the first ingredient's mass."
            ),
            lambda: (
                f"The added water is {f(root)} of the final {f(a + root)} kg. Divide and multiply by 100."
            ),
            lambda: (
                f"The weaker batch contributes {f(c - root)} kg of mixture at {a}% sugar."
            ),
            lambda: (
                f"Subtract the final amount from the {a - b} L remaining just before the second draw."
            ),
            lambda: f"The withdrawn {b} L had the initial concentration of {f(root)}%.",
            lambda: f"Double the saving on one item, which is {f(a - root)} rupees.",
            lambda: (
                f"Subtract the cost of {f(root)} rupees from the sale price of {a}."
            ),
            lambda: (
                f"A single {b + c}% discount would leave a price of {f(a * (100 - b - c) / 100)} rupees. Subtract this from the successive-discount price."
            ),
            lambda: (
                f"The simple difference is {a - b} percentage points. Subtract the actual growth rate."
            ),
            lambda: (
                "Compare the two recovered costs directly. Subtract the first from the second."
            ),
            lambda: (
                f"Take {b}% of the marked price of {f(root)} rupees to get the discount amount."
            ),
        ][i]()
        if v
        else ""
    )
    lines = [why, f"{formula} = {fmt(root)} {RULES[i].unit}"]
    if v:
        lines.append(f"{follow} The answer is {fmt(value)} {u}.")
    lines.append("Pitfall — " + RULES[i].trap)
    return value, lines
