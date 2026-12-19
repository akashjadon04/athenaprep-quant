"""Editorial corrections and explicit, worked solutions for the sample dataset.

All IDs refer to the immutable zero-based first-run filenames. The academic
decision is intentionally left open for a human. No release is inserted.
"""

import json
from collections import Counter

from app.domain import fmt, proof, solve
from app.engine import parse_option
from scripts.evaluate import ROOT, read, write

# These are unblinded assistant annotations. Errors are counted against the raw student text.
findings = {
    1: "Departure simultaneity is implicit. State it explicitly.",
    2: "Require the same route and exclude stops.",
    3: "Two hours in the wording replaces the specified 24 minutes.",
    5: "The comparison needs the same departure time.",
    14: "The purchase amount can be read as the final price.",
    20: "The return distance is unspecified.",
    21: "Two hours replaces the specified 19 minutes.",
    23: "The departure time and appointment must be fixed.",
    27: "The draft changed the total from 150 to 200 kg.",
    32: "The selling price is already given after both discounts.",
    33: "Sales might refer to revenue or units. Specify units.",
}
# Level 0/1/2 = easy/medium/hard, as assessed by reasoning depth.
levels = [
    0,
    None,
    None,
    None,
    2,
    None,
    0,
    0,
    1,
    1,
    1,
    1,
    0,
    0,
    None,
    1,
    2,
    2,
    0,
    0,
    None,
    None,
    2,
    None,
    0,
    0,
    1,
    None,
    1,
    1,
    0,
    0,
    None,
    None,
    2,
    2,
]


def labels():
    records = []
    for i, level in enumerate(levels):
        d = read(ROOT / "first" / f"{i:02}.json")
        valid = i not in findings
        # Scores concern worked steps. The separately logged writer hint is excluded.
        grades = [2, 2, 2]
        if i in (3, 21, 27, 32):
            grades = [0, 0, 1]
        elif i in findings:
            grades = [1, 1, 1]
        elif i in (4, 10, 11, 16, 17, 22, 28, 29, 34, 35):
            grades = [2, 1, 1]
        elif i in (7, 9, 15, 25):
            grades = [2, 2, 1]
        records.append(
            dict(
                id=i,
                valid=valid,
                level=level,
                grades=grades,
                proposed_key=d["key"],
                note=findings.get(i, "Consistent at the stated precision."),
            )
        )
    write("audit.json", records)


# Retain the original numerical specification. Clarify only the student wording.
edits = {
    1: "Rohan and Meera leave opposite ends of a 720 km highway at the same time. They drive towards one another at constant speeds of 48 and 60 km/h. How many minutes pass before they meet?",
    2: "Rajesh drives from Mumbai to Pune at 52 km/h and returns along the same road at 26 km/h without stopping. What is the average speed in km/h over the entire trip?",
    3: "A van leaves Rameshpur at 45 km/h. After 24 minutes a car leaves the same point at 72 km/h on the same road. Both maintain their speeds. How many minutes after the car starts does it catch the van?",
    5: "A driver always leaves home at the same time for an appointment. At 48 km/h the driver arrives 20 minutes late. At 72 km/h the driver arrives 7 minutes early. What is the length of the route in km?",
    7: "A Delhi merchant packs 160 kg of a blend made only of tea and spices. Their masses are in the ratio 11 to 5 respectively. How many kilograms of the blend are tea?",
    11: "A shopkeeper has 60 litres of a uniform sugar solution. He removes 15 litres of the mixture and tops it back up with water. The result is 39% sugar by volume. What percentage of the original volume was sugar? Assume additive volumes.",
    14: "Mr Sharma sees a bicycle marked at Rs 6400. The shopkeeper offers 15% off the marked price and then a further 10% off the reduced price. How many rupees does Mr Sharma pay?",
    16: "Arjun sells two sarees for Rs 10800 each. The first earns 20% on its cost and the second loses 25% on its cost. What is the combined loss in rupees?",
    17: "Arjun buys a laptop for Rs 5700. He offers a buyer a 20% discount on the marked price and pays a platform fee of 5% of the discounted price. What marked price in rupees gives him a net profit of 20% on cost?",
    20: "A vehicle travels from Delhi to Chandigarh at 60 km/h and returns along the identical route at 40 km/h without stopping. Find its overall average speed in km/h.",
    35: "A shopkeeper pays Rs 3600 for a watch. A buyer receives 20% off the marked price, and the shopkeeper pays an agent 10% of what the buyer paid. What price in rupees should be marked to earn 25% on cost after commission?",
}
worked = {
    0: [
        "Driving time is 864/64 = 13.5 hours.",
        "Convert to 810 minutes. The stop adds 16 minutes, giving 826 minutes.",
    ],
    1: [
        "The gap shrinks at 48 + 60 = 108 km/h.",
        "At that rate 720 km takes 20/3 hours, or 400 minutes.",
    ],
    19: [
        "Together the drivers cover 54 + 72 = 126 km per hour.",
        "They meet after 567/126 = 4.5 hours. Multiplying by 60 gives 270 minutes.",
    ],
    2: [
        "Take 52 km as a convenient length for each leg. The distance cancels in the average.",
        "The outward leg takes 1 hour and the return takes 2. Divide 104 km by 3 hours to get 104/3 km/h.",
    ],
    3: [
        "The van's lead is 45 times 24/60 = 18 km.",
        "The car gains 72 - 45 = 27 km each hour. Closing 18 km takes 2/3 hour, or 40 minutes.",
    ],
    20: [
        "Choose 120 km each way. The two durations are 2 and 3 hours.",
        "Total distance is 240 km in 5 hours. The average speed is 48 km/h.",
    ],
    4: [
        "Take total distance D. Driving time is D/120 + D/80 = D/48 hours.",
        "Elapsed time is D/45 hours, so D/45 - D/48 = 20/60.",
        "The difference is D/720. Therefore D = 240 km. Five hours of driving and a third of an hour stopped confirm 45 km/h.",
    ],
    5: [
        "The faster journey saves 20 + 7 = 27 minutes because the arrival times straddle the appointment.",
        "For distance D, D/48 - D/72 = 27/60 hours. Hence D/144 = 0.45 and D = 64.8 km.",
    ],
    6: [
        "The original blend contains 150 times 0.24 = 36 kg of sugar.",
        "The extra 9 kg is pure sugar, so the total becomes 45 kg.",
    ],
    7: [
        "There are 11 + 5 = 16 equal parts by mass.",
        "Each part weighs 160/16 = 10 kg. Tea accounts for 11 parts, or 110 kg.",
    ],
    8: [
        "There are 420 times 0.30 = 126 kg of salt. Water leaves this mass unchanged.",
        "For 126 kg to represent 18%, the final mass must be 700 kg. Add 700 - 420 = 280 kg.",
    ],
    9: [
        "If x kg is stronger, the sugar balance is 0.45x + 0.15(720 - x) = 0.35 times 720.",
        "Subtract the weak baseline. Then 0.30x = 144 and x = 480 kg.",
    ],
    26: [
        "Salt mass stays at 192 times 0.15 = 28.8 kg.",
        "The final solution weighs 28.8/0.12 = 240 kg. Add 48 kg of water.",
    ],
    10: [
        "Each cycle removes 10/400 of the syrup then present, leaving a factor of 39/40.",
        "After the first draw 390 litres remain. After the second, 390 times 39/40 = 380.25 litres.",
    ],
    11: [
        "Replacing 15 of 60 litres removes one quarter of the sugar. Volume returns to 60 litres.",
        "The new concentration equals 3/4 of the original. Solve 0.75p = 39 to obtain 52%.",
    ],
    28: [
        "Each replacement leaves 140/160 = 7/8 of the original juice then in the tank.",
        "The first leaves 140 litres. The next leaves 140 times 7/8 = 122.5 litres.",
    ],
    12: [
        "The discount is 5250 times 0.24 = Rs 1260.",
        "Subtract the saving from the marked price. The seller receives Rs 3990.",
    ],
    13: [
        "The selling price is 120% of the original cost.",
        "Divide 2520 by 1.20 to get Rs 2100. The Rs 420 difference is one fifth of cost.",
    ],
    30: [
        "The buyer pays 84% of the marked price.",
        "Multiply 3750 by 0.84 to obtain Rs 3150.",
    ],
    14: [
        "After 15% off, the price becomes 6400 times 0.85 = Rs 5440.",
        "The second discount is Rs 544. Subtract it to obtain Rs 4896.",
    ],
    15: [
        "Start with a revenue index of 100. Prices become 1.26 times as large and volume becomes 0.83 times as large.",
        "The new revenue index is 104.58. Its increase over 100 is 4.58%.",
    ],
    16: [
        "The costs are 10800/1.20 = Rs 9000 and 10800/0.75 = Rs 14400.",
        "The total cost is Rs 23400. Receipts are Rs 21600. The loss is Rs 1800.",
    ],
    17: [
        "Required net proceeds are 5700 times 1.20 = Rs 6840.",
        "The seller keeps 95% of the 80% paid, or 76% of the mark. Divide 6840 by 0.76 to obtain Rs 9000.",
    ],
    35: [
        "The target is 3600 times 1.25 = Rs 4500. The agent keeps one tenth, so the buyer must pay Rs 5000.",
        "The buyer pays 80% of the mark. Divide 5000 by 0.80 to obtain Rs 6250.",
    ],
}


def samples():
    rows = []
    for n, (i, steps) in enumerate(worked.items(), 1):
        d = read(ROOT / "first" / f"{i:02}.json")
        args = tuple(d["args"])
        ans = proof(d["rule"], args)
        assert len(ans) == 1 and ans[0] == solve(d["rule"], args)[0]
        opts = [parse_option(x, d["unit"]) for x in d["options"]]
        assert len(set(opts)) == 4 and opts.index(ans[0]) == d["key"]
        orig = d["stem"]
        row = dict(
            id=n,
            source=f"first/{i:02}.json",
            edited=i in edits,
            status="evaluation sample",
            topic=d["topic"],
            level=d["level"],
            skill=d["skill"],
            stem=edits.get(i, orig),
            unit=d["unit"],
            options=d["options"],
            key=d["key"],
            answer=fmt(ans[0]),
            steps=steps,
            reference=d["rule"] + 1,
        )
        rows.append(row)
    assert len(rows) == 24 and set(Counter(r["topic"] for r in rows).values()) == {8}
    assert set(Counter(r["level"] for r in rows).values()) == {8}
    write("samples.json", rows)
    (ROOT / "samples.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    )


if __name__ == "__main__":
    labels()
    samples()
