"""Give the writer an underrepresented setting before it writes a fixed brief."""

from collections import Counter
from random import Random
from .author import BRANDS
from .lessons import FORMS, render
from .search import index


def setting(method, seed, args, variant, previous):
    if method != 17 or not previous:
        return ""
    names = Random(seed).sample(list(dict.fromkeys(BRANDS)), 5)
    nouns = FORMS[method][4]
    counts = Counter(noun for noun in nouns for q in previous if f"a {noun} costs" in q)
    # Use the sparsest setting and check the likely wording against the entire
    # bank. It is guidance only. The real output must go through the same gate.
    candidates = []
    for name in names:
        for noun in nouns:
            if counts[noun] > min(counts[n] for n in nouns) + 1:
                continue
            text = render(method, args, variant, name, noun)
            near = index().nearest(text, previous)
            candidates.append((near["score"], name, noun))
    _, name, noun = min(candidates)
    return f"Choose the {noun} context and the name {name} to vary the retail setting. "
