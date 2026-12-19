"""Original multi-constraint questions. The model sees proposals without answers.

This path has no access to student records, editorial decisions or releases.
A separate module re-solves each printed problem before it is returned.
"""

from fractions import Fraction as F
from random import Random
from secrets import randbits
import re
from .exam_check import verify

SKILLS = (
    (
        "Motion",
        "Pursuit with a delayed start",
        "2023",
        "Simultaneous meeting",
        "Find the meeting time and position in different frames. The delayed rider has less time but travels from the original start.",
    ),
    (
        "Motion",
        "Two route schedules",
        "2024",
        "Two travel schedules",
        "Recover speed from the remaining fractions, remove the stop and use the difference in time per kilometre.",
    ),
    (
        "Mixtures",
        "Reverse a partial withdrawal",
        "2024",
        "Changing concentration",
        "Undo the final addition, reconstruct the mixture before the withdrawal, then reverse the first dilution.",
    ),
    (
        "Mixtures",
        "Strict concentration threshold",
        "2023",
        "Threshold dilution",
        "Update the concentration after every replacement. Check the previous cycle and distinguish the water added from water left in the tank.",
    ),
    (
        "Percentages",
        "Overlapping payroll groups",
        "2024",
        "Overlapping groups",
        "Recover the separate bases of three overlapping totals, then apply the three different bonus rates.",
    ),
    (
        "Percentages",
        "Repurchase and commission",
        "2023",
        "Buyback margin",
        "Separate the transactions and reverse the fee on the second sale. A common profit percentage uses the original cost.",
    ),
)
NAMES = (
    "Kaveri",
    "Saffron",
    "Indigo",
    "Tamarind",
    "Sandalwood",
    "Amber",
    "Jasmine",
    "Sapphire",
    "Monsoon",
    "Juniper",
    "Lotus",
    "Marigold",
    "Banyan",
    "Chinar",
    "Orchid",
    "Copper",
)


def plan(kind, rng):
    choose = rng.choice
    n = rng.randint
    name = choose(NAMES)
    if kind == 0:
        a = n(3, 6)
        b = a + n(1, 4)
        t = choose([40, 50, 60, 70, 80, 90, 100, 120, 150, 180])
        lag = choose([5, 10, 15, 20] if t >= 60 else [5, 10])
        speed = choose([x for x in range(b + 2, 17) if (t - lag) * x > b * t + 15])
        gap = (b - a) * t
        behind = speed * (t - lag) - b * t
        stem = f"On the {name} straight course, rider A starts {gap} m ahead of B. They set off together in the same direction at {a} and {b} m/s respectively. C waits at a point {behind} m behind B’s starting point and leaves {lag} seconds later. All ride at constant speeds. At what speed in m/s must C ride to meet both at the exact instant B catches A?"
        return (
            stem,
            "m/s",
            speed,
            [speed - 1, speed + 1, b, speed + 2],
            [
                f"B closes {b - a} m each second. The first two meet after {gap} ÷ {b - a} = {t} seconds.",
                f"The meeting point is {b * t} m beyond B’s start. C must cover {behind} + {b * t} = {speed * (t - lag)} m.",
                f"C rides for {t} − {lag} = {t - lag} seconds. The required speed is {speed * (t - lag)} ÷ {t - lag} = {speed} m/s.",
                f"Check both positions from B’s start. A reaches {gap} + {a} × {t} = {b * t} m and C reaches {speed} × {t - lag} − {behind} = {b * t} m.",
            ],
        )
    if kind == 1:
        # Pick mutually consistent facts with a realistic first-leg speed.
        f, g, nominal = choose(
            [
                (60, 50, 60),
                (50, 40, 72),
                (40, 25, 60),
                (75, 60, 72),
                (50, 25, 48),
                (60, 40, 72),
            ]
        )
        last = nominal * (100 - f) // (100 - g)
        actual = choose([nominal * 2 // 3, nominal * 3 // 4, nominal * 5 // 6])
        scheduled = n(3, 13) * 30
        pause = n(5, 24)
        dist = nominal * scheduled // 60
        delay = 60 * dist // actual + pause - scheduled
        stem = f"The {name} coach timetable allocates {g}% of the driving time to the first {f}% of a route. The rest is driven at {last} km/h. No stop is scheduled. On a diversion-free day the coach leaves on time, drives the same route at a uniform {actual} km/h, stops for {pause} minutes and arrives {delay} minutes late. How long is the route in km?"
        return (
            stem,
            "km",
            dist,
            [
                dist + nominal // 4,
                dist - nominal // 4,
                actual * scheduled // 60,
                dist + pause,
            ],
            [
                f"The final {100 - f}% of the route takes {100 - g}% of the planned time. The planned average is {last} × {100 - g}/{100 - f} = {nominal} km/h.",
                f"The extra driving time is {delay} − {pause} = {delay - pause} minutes. The stop must be removed first.",
                f"Each kilometre adds 60/{actual} − 60/{nominal} minutes. Dividing {delay - pause} by this difference gives {dist} km.",
                f"Check the clock. The actual trip takes {60 * dist // actual} + {pause} minutes. Subtracting {scheduled} scheduled minutes gives {delay} minutes.",
            ],
        )
    if kind == 2:
        take = choose([10, 20, 25, 30, 40])
        conc = choose([60, 70, 75, 80])
        half = 20 * n(2, 14)
        added = n(4, half // 2)
        remain = half * (100 - take) // 100
        pure = F(remain * (2 * conc - 100), 100 - conc)
        if pure.denominator != 1:
            return plan(kind, rng)
        pure = int(pure)
        vol = 2 * half - added
        stem = f"At {name} Foods a tank holds syrup and water. Adding {added} L of water brings the syrup concentration to exactly half by volume. Next, {take}% of the well-mixed liquid is discarded. After {pure} L of pure syrup is added, the tank contains {conc}% syrup by volume. Volumes add. How many litres were in the tank before any change?"
        return (
            stem,
            "L",
            vol,
            [2 * half, remain * 2 - added, vol + 2 * added, half],
            [
                "After the withdrawal the remaining syrup and water volumes are equal. Call each volume x litres.",
                f"The final fraction is (x + {pure})/(2x + {pure}) = {conc}/100. Rearranging gives {2 * conc - 100}x = {(100 - conc) * pure}, so x = {remain}.",
                f"Each ingredient retained {100 - take}% of its volume. Before withdrawal the total was 2 × {remain} × 100/{100 - take} = {2 * half} L. Undo the added water to obtain {vol} L.",
                f"Check the final mix. {remain + pure} L of syrup in {2 * remain + pure} L makes {conc}%.",
            ],
        )
    if kind == 3:
        factor = choose([5, 6, 8, 10, 12])
        draw = n(4, 18)
        tank = draw * factor
        start = choose([60, 65, 70, 75, 80, 85, 90, 95])
        threshold = choose([15, 20, 25, 30, 35, 40, 45])
        concentration = F(start)
        count = 0
        while concentration >= threshold:
            last = concentration
            concentration *= F(factor - 1, factor)
            count += 1
        stem = f"At {name} Labs a full {tank} L tank contains {start}% dye by volume. A cycle removes {draw} L of the well-mixed contents and replaces it with the same volume of water. Volumes add. The lab stops immediately after the first cycle that brings the dye concentration strictly below {threshold}%. How many litres of water have been added in total?"
        answer = count * draw
        return (
            stem,
            "L",
            answer,
            [answer - draw, answer + draw, answer + 2 * draw, tank],
            [
                f"Each withdrawal leaves {tank - draw}/{tank} of the dye. Refilling restores the volume but adds no dye.",
                f"After n cycles the concentration in percent is {start} × ({factor - 1}/{factor})ⁿ.",
                f"At cycle {count - 1} it is about {float(last):.3f}%. At cycle {count} it is about {float(concentration):.3f}%. The sequence decreases, so the second value is the first below {threshold}%.",
                f"Count every refill, including the last one. {count} × {draw} = {answer} L.",
            ],
        )
    if kind == 4:
        a, b, c = rng.sample(range(12, 83), 3)
        x, y, z = rng.sample([4, 5, 6, 7, 8, 10, 12, 15], 3)
        answer = 10 * (a * x + b * y + c * z)
        stem = f"At {name} Works the entire payroll is divided among teams A, B and C. The combined wages in rupees are {1000 * (a + b)} for A and B, {1000 * (b + c)} for B and C, and {1000 * (a + c)} for A and C. Each team receives a bonus on its own wages. The respective rates are {x}%, {y}% and {z}%. What is the total bonus in rupees?"
        return (
            stem,
            "Rs",
            answer,
            [
                answer * 2,
                10 * (a * y + b * x + c * z),
                answer + 10 * b * y,
                answer - 10 * a * x,
            ],
            [
                f"Each wage appears in two totals. Halving their sum gives a payroll of Rs {1000 * (a + b + c)}.",
                f"Subtract the pair missing each team. Wages are Rs {a * 1000}, Rs {b * 1000} and Rs {c * 1000} for A, B and C.",
                f"Apply the rates separately. The bonuses are Rs {10 * a * x}, Rs {10 * b * y} and Rs {10 * c * z}, giving Rs {answer}.",
                f"Check that A and C together earn Rs {1000 * (a + c)} and that B occurs only once in the final sum.",
            ],
        )
    if kind == 5:
        gain, rebate, fee, profit = choose(
            [
                (20, 15, 10, 35),
                (25, 20, 5, 30),
                (10, 10, 10, 25),
                (15, 20, 8, 30),
                (20, 25, 15, 40),
                (25, 12, 10, 40),
            ]
        )
        cost = 100 * (100 - fee) * n(1, 20)
        sold = cost * (100 + gain) // 100
        bought = sold * (100 - rebate) // 100
        target = cost * profit // 100
        net = target + bought - sold + cost
        gross, rem = divmod(net * 100, 100 - fee)
        if rem:
            raise ArithmeticError("Unexpected fractional price")
        stem = f"A {name} dealer buys a machine for Rs {cost} and sells it at a {gain}% profit. The dealer then buys it back for {rebate}% less than that selling price. On the final sale the dealer pays a fee of {fee}% of the final selling price. There are no other costs. For total profit across both trades to equal {profit}% of the original cost, what must the final selling price be in rupees?"
        return (
            stem,
            "Rs",
            gross,
            [net, net + net * fee // 100, gross + sold - cost, bought + target],
            [
                f"The first sale brings Rs {sold}, so the first profit is Rs {sold - cost}. Buying back costs {sold} × {100 - rebate}/100 = Rs {bought}.",
                f"The overall profit target is Rs {target}. The second trade must therefore earn Rs {target - (sold - cost)} after the fee.",
                f"The dealer must keep Rs {net}, which is {100 - fee}% of the final price. That price is {net} × 100/{100 - fee} = Rs {gross}.",
                f"Check cash flow. {sold} + {net} − {cost} − {bought} = {target} rupees.",
            ],
        )
    raise ValueError("Unknown method")


def assemble(kind, seed, proposal):
    stem, unit, answer, traps, steps = proposal
    distractors = list(dict.fromkeys(v for v in traps if v > 0 and v != answer))
    if len(distractors) < 3:
        raise ValueError("Insufficient unique distractors")
    options = distractors[:3] + [answer]
    Random(seed).shuffle(options)
    topic, title, year, anchor, why = SKILLS[kind]
    q = dict(
        topic=topic,
        title=title,
        year=year,
        anchor=anchor,
        why=why,
        stem=stem,
        unit=unit,
        options=options,
        key=options.index(answer),
        steps=steps,
    )
    q["proof"] = verify(q)
    return q


FIELDS = (
    "lead m, first speed, second speed, gap m, delayed start seconds",
    "first time %, first distance %, last speed, uniform speed, stop minutes, late minutes",
    "water added, withdrawal %, pure syrup added, target %",
    "tank L, initial %, draw L, threshold %",
    "AB, BC, AC wages, then three respective bonus rates",
    "cost, first gain %, repurchase reduction %, fee %, profit target %",
)


def signature(text):
    return tuple(int(x) for x in re.findall(r"\d+", text))


def generate(kind, seed=None, used=()):
    from .compact import choose

    if seed is None:
        seed = randbits(48)
    rng = Random(seed)
    proposals = []
    for _ in range(80):
        proposal = plan(kind, rng)
        if signature(proposal[0]) in used or signature(proposal[0]) in {
            signature(p[0]) for p in proposals
        }:
            continue
        if len({v for v in proposal[3] if v > 0 and v != proposal[2]}) < 3:
            continue
        proposals.append(proposal)
        if len(proposals) == 4:
            break
    if len(proposals) != 4:
        raise ValueError("Could not build a distinct slate")
    profiles = [
        next(x for x in NAMES if x in p[0]) + " " + ", ".join(map(str, signature(p[0])))
        for p in proposals
    ]
    pick, trace = choose(profiles, SKILLS[kind][1] + " given " + FIELDS[kind])
    trace.update(proposals=profiles)
    body = assemble(kind, seed, proposals[pick])
    body.update(inference=trace, seed=seed)
    return body
