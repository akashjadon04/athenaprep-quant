"""Evidence lookup for staff. A high rank alone never validates a question."""

import json
from pathlib import Path
from functools import lru_cache
from .search import index, card


def retrieve(query):
    ix = index()
    indices = ix.search(query, "all")["Rerank"][:3]
    scores = ix.rerank([(query, ix.docs[i]) for i in indices])
    return dict(
        ids=list(map(int, indices)),
        similarity=round(float((ix.vec @ ix.vector(query)).max()), 4),
        relevance=round(float(scores[0]), 4),
    )


@lru_cache(maxsize=1)
def policy():
    return json.loads(Path("data/scope/calibration.json").read_text())


def recommend(query):
    config = policy()
    if config["snapshot"] != index().digest:
        raise ValueError("The reference index has changed. Recalibrate before use.")
    result = retrieve(query)
    accept = result["relevance"] >= config["cutoff"]
    return dict(
        **result,
        cutoff=config["cutoff"],
        accepted=accept,
        match=card(result["ids"][0]) if accept else None,
    )
