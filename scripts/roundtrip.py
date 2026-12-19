"""Stress arithmetic and rendering, separate from measurements of a model."""

from collections import Counter
from fractions import Fraction
from pathlib import Path

from app.author import alternatives, briefs
from app.certify import equation, recover
from app.domain import proof
from app.editorial import copyedit, lesson
from app.lessons import FORMS, render, satisfies
from scripts.holdout import save


def run():
    seen = set()
    stats = Counter()
    failures = []
    for i, form in enumerate(FORMS):
        for variant in (0, 1):
            for j in range(50):
                seed = 932019 + 7919 * i + 137 * j
                args = briefs(i, variant, seed, ())[0]
                seen.add((i, variant, tuple(args)))
                noun = form[4][j % len(form[4])]
                stem = copyedit(render(i, args, variant, "Indigo", noun))
                k = (i, tuple(args), variant)
                options, key, notes = alternatives(i, args, variant, seed)
                try:
                    assert recover(stem, True) == k
                    method, facts, target = recover(stem, True)
                    assert len(proof(method, facts)) == 1
                    checks = [
                        satisfies(method, facts, target, Fraction(x)) for x in options
                    ]
                    assert checks == [v == key for v in range(4)]
                    assert len(set(map(Fraction, options))) == 4
                    assert notes[key] == "Correct result"
                    line = lesson(i, args, variant, stem)[1]
                    assert equation(line, method, facts, target, 1)
                    assert not equation("1 + " + line, method, facts, target, 1)
                    assert recover(stem + " Find another quantity.", True) is None
                    stats["verified"] += 1
                    stats["choices"] += len(options)
                except Exception as exc:
                    failures.append(
                        dict(
                            rule=i,
                            variant=variant,
                            seed=seed,
                            reason=type(exc).__name__,
                        )
                    )
                stats["assigned"] += 1
    return dict(**stats, unique_form_and_values=len(seen), failures=failures)


if __name__ == "__main__":
    results = run()
    save(Path("data/inspection/stress.json"), results)
    print(str(results)[:360])
    assert not results["failures"]
