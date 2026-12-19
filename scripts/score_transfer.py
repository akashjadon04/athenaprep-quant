"""Recalculate all new-method comparisons from frozen calls and explicit editorial findings."""

import json
from pathlib import Path
from app.options import distinct
from scripts.holdout import sha, save
from scripts.guided import examples
from scripts.final_types import verified
from app.domain import LEVELS


def load(p):
    return json.loads(Path(p).read_text())


def calculate():
    cases = examples()
    final = load("data/final/briefs.json")
    assert verified() == [r["answer"] for r in final]
    issues = load("data/guided/issues.json")
    grades = load("data/transfer/grades.json")
    edits = load("data/guided/editorial.json")
    alts = load("data/guided/alternates.json")
    papers = []
    arms = []
    for group, folder, indexes, name in [
        (0, "transfer", range(24), "Free-form · 9B"),
        (1, "guided", range(24), "Same briefs · 4B"),
        (2, "guided", range(24, 36), "Fresh briefs · 4B"),
        (3, "final", range(12), "Choice guard · 4B"),
    ]:
        directory = Path("data") / folder
        spec = load(directory / "manifest.json")
        assert all(sha(p) == h for p, h in spec["hashes"].items())
        rows = []
        matrix = [[0] * 3 for _ in range(3)]
        for i in indexes:
            r = load(directory / f"{i:02}.json")
            ref = (final if group == 3 else cases)[i]
            record = dict(id=i, **ref, valid=False, issue="")
            rows.append(record)
            if "error" in r:
                record["issue"] = (
                    "Incomplete structured output. The attempt counts as a failure."
                )
                continue
            saved = {k: v for k, v in r.items() if k != "trace"}
            record["result"] = saved
            assert r["stem"] in r["trace"]["reader"]["prompt"]
            mismatch = ref["answer"] != r["options"][r["key"]]
            assert r["options"][r["key"]] == r["answer"]
            matrix[LEVELS.index(ref["level"])][LEVELS.index(r["level"])] += 1
            issue = issues.get(folder, {}).get(str(i), "")
            if group == 0:
                record["grades"] = grades[str(i)]
            if mismatch:
                issue = "The displayed key contradicts the separate solution."
            if len(set(r["options"])) != 4:
                issue += " A repeated choice invalidates the question."
            record["valid"] = not issue
            record["issue"] = issue.strip()
            if group:
                j = i if group != 3 else i + 36
                assert not mismatch
                stem = edits.get(str(j), r["stem"]).replace("$", "")
                if issue.strip() and not r["flags"] and str(j) not in edits:
                    continue
                if group < 3:
                    opts, k = distinct(r["options"], ref["answer"], alts[i], 134 + i)
                else:
                    opts, k = r["options"], r["key"]
                assert len(set(opts)) == 4 and opts[k] == ref["answer"]
                papers.append(
                    dict(
                        record=j + 36,
                        stem=stem,
                        topic="New methods",
                        unit="",
                        level=ref["level"],
                        skill=ref["type"],
                        variant=0,
                        key=k,
                        options=list(map(str, opts)),
                        steps=[ref["note"]],
                        source=folder + f"/{i:02}.json",
                        wording_edited=stem != r["stem"],
                        choices_repaired=bool(r["flags"]),
                    )
                )
        agreement = sum(matrix[i][i] for i in range(3))
        arms.append(
            dict(
                name=name,
                n=len(rows),
                produced=sum("result" in r for r in rows),
                usable=sum(r["valid"] for r in rows),
                agreement=agreement,
                matrix=matrix,
                repeated=sum(
                    "Equivalent options" in r.get("result", {}).get("flags", [])
                    for r in rows
                ),
                prevented=sum(
                    bool(r.get("result", {}).get("proposal_flags")) for r in rows
                ),
                rows=rows,
            )
        )
    report = dict(
        arms=arms,
        practice=len(papers),
        wording_edits=sum(p["wording_edited"] for p in papers),
        choice_repairs=sum(p["choices_repaired"] for p in papers),
    )
    return report, papers


if __name__ == "__main__":
    report, items = calculate()
    for a in report["arms"]:
        print({k: v for k, v in a.items() if k != "rows"})
    print({k: v for k, v in report.items() if k != "arms"})
    save(Path("data/transfer/report.json"), report)
    save(Path("data/transfer/practice.json"), items)
