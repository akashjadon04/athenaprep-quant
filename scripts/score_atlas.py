"""Grade both policies from frozen author/reader transcripts. Never invoke a model."""

from pathlib import Path
import json
from fractions import Fraction
from scripts.holdout import save, sha
from scripts.independent import expected

from scripts.reserve import answers as reserve_answers


def score(batch="atlas"):
    base = Path("data") / batch

    def load(name):
        return json.loads((base / name).read_text())

    final = batch == "reserve"
    if final:
        for name, digest in load("lock.json")["hashes"].items():
            assert sha(base / name) == digest
    prev = load("original/manifest.json")
    post = load("revised/manifest.json")
    assert sha(base / "original/manifest.json") == post["input"]
    for p, digest in {**prev["hashes"], **post["code"]}.items():
        assert sha(p) == digest, p
    gold = load("answers.json")
    assert list(map(str, reserve_answers() if final else expected()["atlas"])) == gold
    briefs = load("briefs.json")
    assert prev["inputs"] == sha(base / "briefs.json") and prev["rubric"] == sha(
        base / "levels.json"
    )
    findings = load("findings.json")
    assignments = load("levels.json")
    assert (
        len(gold)
        == len(briefs)
        == len(assignments)
        == len(set(briefs))
        == (36 if final else 48)
    )
    rows = []
    for i, ((name, level, why), brief, answer) in enumerate(
        zip(assignments, briefs, gold)
    ):
        row = dict(id=i, skill=name, level=level, why=why, brief=brief, expected=answer)
        first = load(f"original/{i:02}.json")
        later = load(f"revised/{i:02}.json")
        assert later["source_hash"] == sha(base / f"original/{i:02}.json")
        assert later["trace"][: len(first["trace"])] == first["trace"]
        for label, q in (("original", first), ("revised", later)):
            issue = findings[label].get(str(i), {})
            made = "stem" in q
            valid = (
                made
                and len(q["options"]) == len(set(q["options"])) == 4
                and 0 <= q["key"] < 4
                and q["options"][q["key"]] == q["answer"]
            )
            key_ok = valid and q["answer"] == Fraction(answer)
            clear = bool(valid and not q["flags"])
            usable = bool(
                clear
                and key_ok
                and q["reader"]["answer"] == Fraction(answer)
                and q["reader"]["unique"]
                and q["steps"]
                and not issue
            )
            row[label] = dict(
                produced=made,
                correct=key_ok,
                clear=clear,
                usable=usable,
                flags=q.get("flags", [q.get("message", q.get("error"))]),
                level=q.get("level"),
                answer=q.get("answer"),
                read=q.get("reader", {}).get("answer"),
                calls=len(q["trace"]),
                steps=q.get("steps", []),
                stem=q.get("stem"),
                issues=issue,
            )
        rows.append(row)
    stats = {}
    for label in ("original", "revised"):
        data = [r[label] for r in rows]
        counter = {
            name: sum(d[name] for d in data)
            for name in ("produced", "correct", "clear", "usable", "calls")
        }
        counter.update(
            wrong_clear=sum(d["clear"] and not d["correct"] for d in data),
            explanation=sum("explanation" in d["issues"] for d in data),
            wording=sum("wording" in d["issues"] for d in data),
            matches=sum(r["level"] == r[label]["level"] for r in rows),
        )
        scores = []
        for level in ("Easy", "Medium", "Hard"):
            tp = sum(r["level"] == r[label]["level"] == level for r in rows)
            support = sum(r["level"] == level for r in rows)
            guessed = sum(d["level"] == level for d in data)
            scores.append(2 * tp / (support + guessed))
        counter["macro_f1"] = round(sum(scores) / 3, 3)
        stats[label] = counter
    return dict(stats=stats, rows=rows)


if __name__ == "__main__":
    for name in ("atlas", "reserve"):
        result = score(name)
        print(name, result["stats"])
        save(Path("data") / name / "report.json", result)
