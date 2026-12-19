"""Paired audit on identical first attempts, no inference or replacement."""

from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
from app.certify import verify
from app.editorial import audit
from app.engine import parse_option
from scripts.holdout import sha, save

BASE = Path("data/inspection")


def mutate(original, case):
    q = deepcopy(original)
    bank = []
    other = (q["key"] + 1) % 4
    match case:
        case "wrong_key":
            q["key"] = other
        case "missing":
            q["stem"] = q["stem"].replace(" of equal distance", "")
        case "equivalent":
            x = F(q["options"][q["key"]])
            q["options"][other] = f"{2 * x.numerator}/{2 * x.denominator}"
        case "explanation":
            q["steps"][1] = q["steps"][1].split(" = ")[0] + " = 1 Rs"
        case "reference":
            q["evidence"]["cards"][0]["id"] = "retired"
        case "duplicate":
            bank = [original]
        case "unrelated":
            q["stem"] = "A sector has radius 12 cm and angle 45 degrees. Find its area."
        case "leak":
            q["hint"] = "The answer is " + q["options"][q["key"]] + "."
        case "changed_target":
            q["stem"] = q["stem"].rsplit(".", 1)[0] + ". Find the departure time."
        case "mislabel":
            q["topic"] = "Mixtures"
        case "conflict":
            q["option_notes"][other] = "Correct result"
        case "counterfeit":
            q["read_hash"] = "0" * 64
        case _:
            raise ValueError(case)
    if q == original and not bank:
        raise ValueError(case)
    return q, bank


def compare():
    for fname, expected in json.loads((BASE / "lock.json").read_text())[
        "sha256"
    ].items():
        assert sha(Path("data") / fname) == expected
    protocol = json.loads((BASE / "protocol.json").read_text())
    gold = json.loads((BASE / "answers.json").read_text())
    items = [
        json.loads((BASE / "items" / f"{j:02}.json").read_text()) for j in range(24)
    ]
    assert len(gold) == len(protocol["tasks"]) == len(items) == 24
    rows = []
    for j, case, reason in [(j, None, "") for j in range(24)] + protocol["holds"]:
        original = items[j]
        if "error" in original:
            rows.append(
                dict(
                    id=j,
                    case=case,
                    reason=reason,
                    original=["Unavailable"],
                    revised=["Unavailable"],
                    error=True,
                )
            )
            continue
        q, bank = mutate(original, case) if case else (original, [])
        row = dict(
            id=j,
            case=case,
            reason=reason,
            stem=q["stem"],
            expected=gold[j],
            level=q["level"],
            options=q["options"],
            key=q["key"],
            steps=q["steps"],
            unit=q["unit"],
            error=False,
        )
        row["key_ok"] = parse_option(q["options"][q["key"]], q["unit"]) == F(gold[j])
        for name, fn in [("original", audit), ("revised", verify)]:
            row[name] = [f for f in fn(q, bank)["flags"] if f != "Similar wording"]
        rows.append(row)
    stats = {}
    for name in ("original", "revised"):
        passed = [r for r in rows if not r[name]]
        stats[name] = dict(
            valid_pass=sum(not r["case"] for r in passed),
            passed=len(passed),
            held=sum(bool(r[name]) and not r["error"] for r in rows[24:]),
            wrong=sum(not r["key_ok"] for r in passed),
            explanation_escapes=sum(r["case"] == "explanation" for r in passed),
            unavailable=sum(r["error"] for r in rows),
        )
    return dict(stats=stats, rows=rows)


if __name__ == "__main__":
    report = compare()
    print(report["stats"])
    save(BASE / "report.json", report)
