"""Exhaustive, model-free numerical checks of production stock, both targets."""

from fractions import Fraction as F
from pathlib import Path

from app.stock import stock
from app.author import alternatives
from app.editorial import lesson, copyedit
from app.certify import equation, recover
from app.lessons import FORMS, render, satisfies
from scripts.hard_audit import solve
from scripts.holdout import save


def audit():
    stats = {}
    for i in (2, 10, 16, 17):
        pool = stock(i)
        assert len(pool) == len(set(pool)) >= 96
        for j, args in enumerate(pool):
            for v in (0, 1):
                stem = copyedit(render(i, args, v, "Indore", FORMS[i][4][0]))
                assert recover(stem, True) == (i, args, v)
                options, k, _ = alternatives(i, args, v, j + 1)
                assert len(set(map(F, options))) == 4
                assert [
                    n for n, x in enumerate(options) if satisfies(i, args, v, F(x))
                ] == [k], (i, args, v)
                if i == 17:
                    assert solve(stem) == F(options[k])
                assert equation(lesson(i, args, v, stem)[1], i, args, v, 1), (
                    i,
                    args,
                    v,
                )
        stats[str(i)] = len(pool)
    return dict(
        facts=stats, targets=sum(stats.values()) * 2, choices=sum(stats.values()) * 8
    )


if __name__ == "__main__":
    results = audit()
    save(Path("data/hard/stock.json"), results)
    print(results)
