"""Held-out closed-scope workload. Only the quantities and scenario go to the author."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from app.author import briefs, key
from app.editorial import generate
from app.search import index
from scripts.holdout import save

BASE = Path("data/inspection")


def freeze():
    path = BASE / "protocol.json"
    if path.exists():
        raise FileExistsError("Preserve the recorded protocol")
    used = set()
    for pattern in [
        "first/??.json",
        "unseen/??.json",
        "paired/*/??.json",
        "trials/*/??.json",
        "round_b/??.json",
    ]:
        for p in Path("data").glob(pattern):
            item = json.loads(p.read_text())
            if "rule" in item:
                used.add(key(item["rule"], item["args"]))
    tasks = []
    for j, (i, v) in enumerate(
        [
            (0, 0),
            (1, 1),
            (2, 0),
            (3, 1),
            (4, 0),
            (5, 1),
            (4, 1),
            (5, 0),
            (6, 0),
            (7, 1),
            (8, 0),
            (9, 1),
            (10, 1),
            (11, 1),
            (7, 0),
            (9, 0),
            (12, 0),
            (13, 1),
            (14, 0),
            (15, 1),
            (16, 0),
            (17, 1),
            (12, 1),
            (17, 0),
        ]
    ):
        seed = 184501 + 7919 * j
        a = briefs(i, v, seed, used)[0]
        used.add(key(i, a))
        tasks.append(dict(rule=i, variant=v, args=a, seed=seed))
    bad = [
        [0, "wrong_key", "Key does not select the unique answer"],
        [4, "missing", "The relative leg lengths are absent"],
        [9, "equivalent", "Two choices have the same rational value"],
        [18, "explanation", "An intermediate step makes a false claim"],
        [10, "reference", "A retrieved note is altered"],
        [12, "duplicate", "The same numerical situation is already in the bank"],
        [1, "unrelated", "A new question cannot inherit a proof from a different stem"],
        [16, "leak", "The hint discloses the proposed answer"],
        [7, "changed_target", "The requested unknown is not verified"],
        [20, "mislabel", "The declared topic contradicts the rendered problem"],
        [22, "conflict", "A distractor is explicitly described as correct"],
        [2, "counterfeit", "The stored revision describes different student wording"],
    ]
    save(
        path,
        dict(
            model="athena:4b",
            tasks=tasks,
            holds=bad,
            criteria="First invocation, no replacement, failures count. Validate the same 36 proposed records with both policies. Similar wording alone was advisory at baseline. Compare using separate calculations.",
        ),
    )


def collect(dest):
    proto = json.loads((BASE / "protocol.json").read_text())
    dest.mkdir(parents=True, exist_ok=True)
    index()

    def one(task):
        j, params = task
        target = dest / f"{j:02}.json"
        if target.exists():
            return
        try:
            q = generate(
                params["rule"],
                params["seed"],
                proto["model"],
                "Rerank",
                "Original Indian business or travel context",
                params["args"],
                variant=params["variant"],
            )
        except Exception as e:
            q = dict(error=type(e).__name__, message=str(e)[:200])
        save(target, q)
        print(j, flush=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(one, enumerate(proto["tasks"])))


if __name__ == "__main__":
    import sys

    if sys.argv[1] == "freeze":
        freeze()
    else:
        collect(Path(sys.argv[1]))
