"""Reference-assisted writing on a supplied educational brief."""

from typing import Literal
from random import Random
from .engine import llm
from .transfer import Strict


class AuthorPlan(Strict):
    question: str
    first_error: int
    second_error: int
    third_error: int


class Assessment(Strict):
    shortest_method: str
    route: Literal["Direct", "Linked", "Interacting"]


WRITE = """Write a single self-contained CAT Quant exam question in polished plain English. Preserve every given number, restriction, unit and exact target. Do not display the solution, answer or options in the question. Also supply three plausible different wrong integer answers each distinct from the correct one. Do not solve or explain.
Brief: {brief}
Verified integer key for distractor design only: {key}"""
ASSESS = """Rate a CAT problem, ignoring number size. Identify the shortest method in under 20 words. Direct means a single standard formula, direct substitution or basic definition. Linked means a short chain combining two ideas, transformations or a repeating calculation. Interacting means a case split, multiple simultaneous restrictions, an optimisation or overcounting with exclusions. Choose the simplest applicable path. Do not compute the answer.
Question: {stem}"""


def generate(brief, answer, seed, model):
    w, writer = llm(WRITE, dict(brief=brief, key=answer), AuthorPlan, model, seed)
    r, reader = llm(ASSESS, dict(stem=w.question), Assessment, model, seed + 1)
    options = [answer, w.first_error, w.second_error, w.third_error]
    Random(seed).shuffle(options)
    flags = [] if len(set(options)) == 4 else ["Equivalent options"]
    return dict(
        stem=w.question,
        options=options,
        key=options.index(answer),
        answer=answer,
        flags=flags,
        level={"Direct": "Easy", "Linked": "Medium", "Interacting": "Hard"}[r.route],
        reason=r.shortest_method,
        trace=dict(writer=writer, reader=reader),
    )
