"""Score frozen traces offline. Assessment never feeds the writer or its guard."""

import json
from pathlib import Path
from hashlib import sha256
from itertools import product
from math import comb
from app.open_guard import inspect
from scripts.challenge_batch import write

OUT = Path("data/field")


def answers():
    def stairs(left, last):
        if left == 0:
            return 1
        if left < 0:
            return 0
        return stairs(left - 1, 1) + (stairs(left - 2, 2) if last != 2 else 0)

    return [
        (24 * 60 - 23 * 60 - 38) + 60 + 12,
        3 + 4 + 8,  # Equate the three small triangle areas to the whole triangle.
        sum(sum(i % j == 0 for j in range(1, 10)) % 2 for i in range(1, 10)),
        stairs(8, 0),
        sum(str(i).count("4") for i in range(1, 100)),
        comb(9, 4) - comb(4, 2) * comb(5, 2),
        sum(b > a for a, b in product(range(1, 7), repeat=2)),
        12 * (5 - 2),
    ]


def compare(folder, expected, extended=False):
    briefs = json.loads((folder / "briefs.json").read_text())
    rows = []
    for i, (text, answer) in enumerate(zip(briefs, expected, strict=True)):
        name = f"{i:02}.json"
        q = json.loads(
            (
                folder / ("revised/" + name if folder.name == "reserve" else name)
            ).read_text()
        )
        row = dict(id=i, expected=answer)
        if "stem" in q:
            now = inspect(text, q, extended=extended)
            key = now["options"][now["key"]]
            assert key == now["answer"] and len(set(now["options"])) == 4
            row.update(
                before=q["answer"],
                after=key,
                old_flags=q["flags"],
                flags=now["flags"],
                proof=now.get("verification"),
            )
            if row["proof"]:
                row.update(steps=now["steps"])
        else:
            row["failure"] = q.get("error", "no draft")
        rows.append(row)
    stats = {}
    for v, flag in [("before", "old_flags"), ("after", "flags")]:
        got = [r for r in rows if v in r]
        clear = [r for r in got if not r[flag]]
        stats[v] = dict(
            assigned=len(rows),
            produced=len(got),
            correct=sum(r[v] == r["expected"] for r in got),
            unflagged=len(clear),
            wrong_unflagged=sum(r[v] != r["expected"] for r in clear),
        )
    return dict(stats=stats, rows=rows)


def main():
    frozen = json.loads((OUT / "protocol.json").read_text())
    for p, h in {
        **frozen["policy"],
        str(OUT / "briefs.json"): frozen["inputs"],
    }.items():
        assert sha256(Path(p).read_bytes()).hexdigest() == h
    previous = Path("data/reserve")
    keys = [
        int(r["expected"])
        for r in json.loads((previous / "report.json").read_text())["rows"]
    ]
    for name, folder, expected in [
        ("regression", previous, keys),
        ("diagnostic", OUT, answers()),
    ]:
        result = compare(folder, expected)
        print(name, result["stats"])
        write(OUT / (name + ".json"), result)

    replay = compare(OUT, answers(), extended=True)
    print("Development replay", replay["stats"])
    write(OUT / "followup.json", replay)


if __name__ == "__main__":
    main()
