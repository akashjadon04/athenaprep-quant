"""Audit the frozen round. Reads existing labels, never generates new ones."""

import json
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import mean

from app.author import key
from app.domain import LEVELS
from app.lab import BASE, TestEdit, experiment
from scripts.holdout import save, sha


def read(path):
    return json.loads(path.read_text())


FAULTS = {
    "wrong_key": "Wrong key",
    "equivalent": "Equivalent options",
    "quantity": "Constraint drift",
    "missing": "Unverified wording",
    "duplicate": "Duplicate",
    "reference": "Reference mismatch",
    "steps": "Explanation mismatch",
}


def calculate():
    spec = read(BASE / "manifest.json")
    assert all(sha(f) == v for f, v in spec["code"].items()), "Unfrozen code change"
    earlier = [
        read(f)
        for pat in [
            "first/*.json",
            "round_b/[0-9][0-9].json",
            "paired/*/*.json",
            "trials/*/*.json",
        ]
        for f in Path("data").glob(pat)
    ]
    previous = {key(r["rule"], r["args"]) for r in earlier if "rule" in r}
    solutions = {s["record"]: s for s in read(BASE / "solutions.json")}
    grades = read(BASE / "explanation_grades.json")
    rows = []
    mutations = []
    failures = []
    matrix = [[0] * 3 for _ in range(3)]
    for n, task in enumerate(spec["tasks"]):
        r = read(BASE / f"{n:02}.json")
        if "error" in r:
            failures.append(n)
            continue
        assert (
            r["seed"] == task["seed"]
            and r["variant"] == task["variant"]
            and r["rule"] == task["rule"]
        )
        assert (
            r["trace"]["digest"] == spec["digest"]
            and r["evidence"]["snapshot"] == spec["snapshot"]
        )
        signature = key(r["rule"], r["args"])
        assert signature not in previous
        previous.add(signature)
        s = solutions[n]
        opt = list(map(Fraction, r["options"]))
        ok = len(set(opt)) == 4 and opt[r["key"]] == Fraction(s["value"])
        clean = experiment(TestEdit(record=n, fault="clean"), historical=True)["checks"]
        usable = bool(
            ok
            and not s.get("issue")
            and clean["witnesses"] == [r["options"][r["key"]]]
            and sum(clean["substitution"]) == 1
        )
        for k, flag in FAULTS.items():
            if k == "missing" and r["rule"] == 4:
                flag = "Missing condition"
            flags = experiment(TestEdit(record=n, fault=k), historical=True)["checks"][
                "flags"
            ]
            mutations.append(
                dict(
                    record=n,
                    fault=k,
                    expected=flag,
                    observed=flags,
                    caught=flag in flags,
                )
            )
        matrix[LEVELS.index(r["level"])][LEVELS.index(s["level"])] += 1
        grade = grades[str(n)]
        assert len(grade) == 3 and all(0 <= g <= 2 for g in grade)
        rows.append(
            dict(
                **{
                    k: r[k]
                    for k in (
                        "stem",
                        "options",
                        "key",
                        "skill",
                        "unit",
                        "topic",
                        "variant",
                        "level",
                        "steps",
                        "option_notes",
                        "seed",
                        "rule",
                    )
                },
                record=n,
                answer=r["options"][r["key"]],
                valid=usable,
                blind=s,
                grades=grade,
                reader=r["reading"]["level"],
                quote=r["reading"]["support"] in r["stem"],
                flags=r["checks"]["flags"],
                source_hit=not r["evidence"]["pinned"],
                seconds=round(
                    sum(r["trace"][who]["seconds"] for who in ("writer", "reader")), 3
                ),
            )
        )
    n = len(spec["tasks"])
    total = sum(r["valid"] for r in rows)
    p = total / n
    z = 1.96
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    radius = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / (1 + z * z / n)
    f1 = mean(
        2 * matrix[j][j] / max(1, sum(matrix[j]) + sum(r[j] for r in matrix))
        for j in range(3)
    )
    report = dict(
        n=n,
        model=spec["model"],
        usable=total,
        accuracy=round(p * 100, 1),
        interval=[round(100 * (center - radius), 1), round(100 * (center + radius), 1)],
        failures=failures,
        passed=sum(not r["flags"] for r in rows),
        minutes=round(sum(r["seconds"] for r in rows) / 60, 2),
        quote=sum(r["quote"] for r in rows),
        hit=sum(r["source_hit"] for r in rows),
        target=sum(r["level"] == r["blind"]["level"] for r in rows),
        reader=sum(r["reader"] == r["blind"]["level"] for r in rows),
        matrix=matrix,
        macro_f1=round(f1, 3),
        explanation=round(mean(sum(r["grades"]) for r in rows), 2),
        acceptable=sum(sum(r["grades"]) >= 5 and r["grades"][0] == 2 for r in rows),
        defects=len(mutations),
        caught=sum(m["caught"] for m in mutations),
        by_fault=dict(Counter(m["fault"] for m in mutations if m["caught"])),
        records=rows,
    )
    save(BASE / "mutations.json", mutations)
    save(BASE / "report.json", report)
    print({k: v for k, v in report.items() if k != "records"})


if __name__ == "__main__":
    calculate()
