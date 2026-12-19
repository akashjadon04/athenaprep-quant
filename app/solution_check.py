"""Cross-check printed explanation quantities from the six displayed briefs.

The literal teaching copy is approved as a form, never paraphrased by the
model. Check its numeric claims too, including both sides of a threshold.
"""

from hashlib import sha256
import re
from fractions import Fraction as F


def numeric(text):
    return [F(x) for x in re.findall(r"\d+(?:\.\d+)?", text)]


def claims(stem, answer):
    n = numeric(stem)
    if "rider A" in stem:
        lead, a, b, gap, lag = n
        time = lead / (b - a)
        point = a * time + lead
        return [
            [b - a, lead, b - a, time],
            [point, gap, point, gap + point],
            [time, lag, time - lag, point + gap, time - lag, answer],
            [lead, a, time, point, answer, time - lag, gap, point],
        ]
    if "coach timetable" in stem:
        time, distance, last, speed, stop, late = n
        actual = 60 * answer / speed
        scheduled = actual + stop - late
        average = 60 * answer / scheduled
        return [
            [100 - distance, 100 - time, last, 100 - time, 100 - distance, average],
            [late, stop, actual - scheduled],
            [60, speed, 60, average, late - stop, answer],
            [actual, stop, scheduled, late],
        ]
    if "syrup" in stem:
        water, lost, pure, pct = n
        remaining = (answer + water) * (100 - lost) / 200
        return [
            [],
            [pure, 2, pure, pct, 100, 2 * pct - 100, (100 - pct) * pure, remaining],
            [100 - lost, 2, remaining, 100, 100 - lost, answer + water, answer],
            [remaining + pure, 2 * remaining + pure, pct],
        ]
    if "dye" in stem:
        tank, start, draw, threshold = n
        cycles = int(answer / draw)
        keep = 1 - draw / tank
        before, after = start * keep ** (cycles - 1), start * keep**cycles
        if not after < threshold <= before:
            raise ValueError("Threshold skipped")
        return [
            [tank - draw, tank],
            [start, keep.numerator, keep.denominator],
            [
                cycles - 1,
                F(f"{float(before):.3f}"),
                cycles,
                F(f"{float(after):.3f}"),
                threshold,
            ],
            [cycles, draw, answer],
        ]
    if "wages" in stem:
        ab, bc, ac, x, y, z = n
        total = (ab + bc + ac) / 2
        a, b, c = total - bc, total - ac, total - ab
        return [
            [total],
            [a, b, c],
            [a * x / 100, b * y / 100, c * z / 100, answer],
            [a + c],
        ]
    if "buys it back" in stem:
        cost, gain, rebate, fee, pct = n
        sale = cost * (100 + gain) / 100
        bought = sale * (100 - rebate) / 100
        net = answer * (100 - fee) / 100
        profit = cost * pct / 100
        return [
            [sale, sale - cost, sale, 100 - rebate, 100, bought],
            [profit, net - bought],
            [net, 100 - fee, net, 100, 100 - fee, answer],
            [sale, net, cost, bought, profit],
        ]
    raise ValueError("Unknown explanation")


def check(item):
    """Apply after the independent key and grammar check."""
    masked = re.sub(r"\d+(?:\.\d+)?", "#", "\n".join(item["steps"]))
    if sha256(masked.encode()).hexdigest() != FORMS.get(item["title"]):
        raise ValueError("Unregistered explanation wording")
    numbers = claims(item["stem"], F(item["options"][item["key"]]))
    if len(item["steps"]) != 4 or any(
        len(step) < 20 or len(step) > 600 for step in item["steps"]
    ):
        raise ValueError("Incomplete solution")
    if [numeric(step) for step in item["steps"]] != numbers:
        raise ValueError("Explanation quantities disagree with the printed facts")


FORMS = {
    "Pursuit with a delayed start": "5e00ba5c2392eef2c354d762877460767965d890f2ff5f67dcc957961d7996a1",
    "Two route schedules": "141da925caa18ce059a8b25448b8b357bca537f8a6cc2f61c080846b2a61aad7",
    "Reverse a partial withdrawal": "61089878dc75fa2c831ceb438da11ecfbbea01e6a32cecef6e652e9310e3e465",
    "Strict concentration threshold": "20729897caadf864282205e0a5d152a9270350fe5dd54c03f3e84387065b5688",
    "Overlapping payroll groups": "089133f9aa5215d6d39d329b9ae2e617875c424d55b477c5d529b712ca3fb926",
    "Repurchase and commission": "93c6f57339db9481760c80d84f7a1a6dfe1b4af303f06f5b7a974e45443c2fc7",
}
