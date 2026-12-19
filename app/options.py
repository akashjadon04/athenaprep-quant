"""Assemble integer MCQs only from supplied and model-proposed choices."""

from random import Random


def distinct(proposals, answer, candidates, seed):
    pool = []
    for x in [*proposals, *candidates]:
        if type(x) is int and x >= 0 and x != answer and x not in pool:
            pool.append(x)
    if len(pool) < 3:
        raise ValueError("Missing plausible alternatives")
    choices = [answer, *pool[:3]]
    Random(seed).shuffle(choices)
    return choices, choices.index(answer)
