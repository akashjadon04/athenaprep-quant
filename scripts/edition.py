"""Create instructor and student files from certified first attempts. No editorial release."""

from pathlib import Path
from fractions import Fraction
import json
from collections import Counter
from app.certify import verify
from app.hints import PROMPTS
from app.engine import parse_option
from scripts.holdout import save
from scripts.independent import expected

BASE = Path("data/inspection")


def compile_examples():
    gold = expected()["inspection"]
    instructor = []
    students = []
    bank = []
    for i, x in enumerate(gold):
        q = json.loads((BASE / "items" / f"{i:02}.json").read_text())
        result = verify(q, bank)
        assert not set(result["flags"]) - {"Similar wording"}, (i, result["flags"])
        assert parse_option(q["options"][q["key"]], q["unit"]) == Fraction(x)
        record = {
            "id": f"QA-S{i + 1:02}",
            "stem": q["stem"],
            "unit": q["unit"],
            "options": dict(zip("ABCD", q["options"], strict=True)),
        }
        teacher = dict(
            record,
            topic=q["topic"],
            skill=q["skill"],
            difficulty=q["level"],
            basis=q["level_reason"],
            hint=PROMPTS[q["rule"]],
            hint_source="Editorial method note",
            correct="ABCD"[q["key"]],
            solution=q["steps"],
            feedback=dict(zip("ABCD", q["option_notes"], strict=True)),
            reference=f"QA-{q['rule'] + 1:02}",
            model=q["model"],
            validation=result,
            status="Awaiting academic review",
        )
        students.append(record)
        instructor.append(teacher)
        bank.append(q)
    return instructor, students


if __name__ == "__main__":
    instructor, students = compile_examples()
    print(Counter(q["difficulty"] for q in instructor))
    save(BASE / "instructor.json", instructor)
    save(BASE / "student.json", students)
