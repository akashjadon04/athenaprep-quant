"""Adapted mathematical conditions. No source text, source answer keys or model training."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import json
from app.refinery import attempt
from scripts.holdout import sha, save

BASE = Path("data/papers")


def run():
    tasks = json.loads((BASE / "briefs.json").read_text())

    def draft(pair):
        i, text = pair
        path = BASE / f"{i:02}.json"
        if path.exists():
            return
        try:
            item = attempt(text, 235780 + 10 * i, "athena:9b")
        except Exception as e:
            item = dict(error=type(e).__name__, message=str(e)[:160])
        save(path, item)
        print(i, flush=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(draft, enumerate(tasks)))


def score():
    from app.search import index

    queries = json.loads((BASE / "briefs.json").read_text())
    rows = []
    ix = index()
    threshold = json.loads(Path("data/retrieval.json").read_text())["threshold"]
    for i, (year, skill, trap, calculation, value) in enumerate(
        json.loads((BASE / "map.json").read_text())
    ):
        t = queries[i]
        record = json.loads((BASE / f"{i:02}.json").read_text())
        similarity = float((ix.vec @ ix.vector(t)).max())
        hit = ix.search(t, "Rerank")["cards"][0]
        rows.append(
            dict(
                id=i,
                year=year,
                skill=skill,
                trap=trap,
                calculation=calculation,
                expected=value,
                brief=t,
                nearest=hit["name"],
                similarity=round(similarity, 4),
                retrieved=similarity >= threshold,
                answer=record.get("answer"),
                correct=record.get("answer") == value,
                flags=record.get("flags", [record.get("error")]),
                steps=record.get("steps", []),
                stem=record.get("stem"),
            )
        )
    return dict(
        rows=rows,
        correct=sum(x["correct"] for x in rows),
        retrieved=sum(x["retrieved"] for x in rows),
        inputs=sha(BASE / "briefs.json"),
    )


if __name__ == "__main__":
    if "collect" in sys.argv:
        run()
    else:
        save(BASE / "report.json", score())
