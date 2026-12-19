"""Standalone exact checks for the six paper-inspired challenge grammars.

No import of the planner, model, answer formula, or latent quantities. Each
relation checks the printed options using numbers recovered from the text.
"""

from fractions import Fraction as F
import re
from hashlib import sha256

# Locked word forms. Changing a condition requires reviewing the relation again.
GRAMMARS = (
    "1515a6e785b4fdeecb4e5c78f37e47bf037bc55a1b3e577d363202c1b2662df5",
    "1e7f759f22764a78a38d8f3b7c72b5630465f3609740a0d0b2a30ae8bb9e482c",
    "286a74ffec99c23d8cb272b3f73959c9f920a0a269fcd858eb815f8a425dd8f6",
    "621acbad2840123571b284946f2f92163b246c88660eac6fa30d74c41943b128",
    "78cefa8795de3e0a11ccf28b316064793ac0ad2e7899df309ed94e7d29050410",
    "d869a1bd374697e4df9a5af98f38de907136df85f6fefcb61e39fb6963c107e1",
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


def read(stem):
    if not isinstance(stem, str) or len(stem) > 1024:
        raise ValueError("Invalid stem")
    masked = re.sub(r"\b[0-9]+\b", "#", stem)
    masked = re.sub(r"\b(?:" + "|".join(NAMES) + r")\b", "NAME", masked)
    if sha256(masked.encode()).hexdigest() not in GRAMMARS:
        raise ValueError("Unregistered wording")
    nums = [int(n) for n in re.findall(r"\b[0-9]+\b", stem)]
    if any(n <= 0 or n > 500000 for n in nums):
        raise ValueError("Invalid quantity")
    if (
        stem.startswith("On the ")
        and "behind B’s starting point" in stem
        and "same direction" in stem
    ):
        gap, a, b, offset, late = nums
        if b <= a or gap <= late * (b - a):
            raise ValueError("No meeting after departure")

        # At time t, C has closed its initial gap to A, who has travelled a*t.
        def fits(v):
            return v * (gap - late * (b - a)) == (gap + offset) * (b - a) + a * gap

        return "m/s", fits, "The three positions agree at the same positive time."
    if (
        "coach timetable" in stem
        and "No stop is scheduled" in stem
        and "arrives" in stem
    ):
        elapsed, part, last, uniform, stop, late = nums
        if not 0 < elapsed < 100 or not 0 < part < 100 or late <= stop:
            raise ValueError("Invalid timing")

        def fits(km):
            planned = F(60 * km, uniform) + stop - late
            return planned > 0 and last * planned * (100 - elapsed) == 60 * km * (
                100 - part
            )

        return "km", fits, "Both schedules reproduce the printed time difference."
    if "syrup and water" in stem and "discarded" in stem and "half by volume" in stem:
        water, withdrawal, addition, percent = nums
        if not 50 < percent < 100 or not 0 < withdrawal < 100:
            raise ValueError("Invalid fractions")

        def fits(original):
            remaining = F((original + water) * (100 - withdrawal), 100)
            return original > water and 100 * (remaining / 2 + addition) == percent * (
                remaining + addition
            )

        return (
            "L",
            fits,
            "Refilling the reconstructed mixture gives the specified concentration.",
        )
    if "dye by volume" in stem and "strictly below" in stem:
        capacity, start, withdrawal, threshold = nums
        if not (0 < withdrawal < capacity and 0 < threshold < start <= 100):
            raise ValueError("Invalid draw")

        def fits(total):
            cycles, rem = divmod(total, withdrawal)
            if rem or not 1 <= cycles <= 100:
                return False
            keep = F(capacity - withdrawal, capacity)
            return start * keep**cycles < threshold <= start * keep ** (cycles - 1)

        return (
            "L",
            fits,
            "The previous concentration is at least the threshold and the next is below it.",
        )
    if "entire payroll" in stem and "own wages" in stem:
        ab, bc, ac, x, y, z = nums
        if min(ab + bc - ac, bc + ac - ab, ab + ac - bc) <= 0:
            raise ValueError("Impossible pair totals")

        # Weight the three printed pair sums directly. Each team occurs twice.
        def fits(total):
            return 200 * total == ab * (x + y - z) + bc * (y + z - x) + ac * (x + z - y)

        return (
            "Rs",
            fits,
            "Weighting the overlapping pairs directly reproduces the bonus.",
        )
    if "sells it" in stem and "buys it back" in stem and "fee of" in stem:
        cost, gain, rebate, fee, profit = nums
        if rebate >= 100 or fee >= 100:
            raise ValueError("Invalid transaction")

        def fits(asking):
            # The first sale and repurchase leave only the rebate as cash in hand.
            return 100 * asking * (100 - fee) + cost * (
                100 + gain
            ) * rebate == 100 * cost * (100 + profit)

        return (
            "Rs",
            fits,
            "Net receipts plus the repurchase saving equal original cost and target profit.",
        )
    raise ValueError("No supported relation")


def verify(item):
    unit, predicate, explanation = read(item["stem"])
    choices = item["options"]
    if (
        item["unit"] != unit
        or len(choices) != 4
        or len(set(choices)) != 4
        or not all(type(x) is int and 0 < x < 1000000 for x in choices)
    ):
        raise ValueError("Wrong units or non-distinct choices")
    hits = [predicate(x) for x in choices]
    if type(item["key"]) is not int or [i for i, ok in enumerate(hits) if ok] != [
        item["key"]
    ]:
        raise ValueError("Incorrect or ambiguous key")
    return dict(fits=hits, relation=explanation)
