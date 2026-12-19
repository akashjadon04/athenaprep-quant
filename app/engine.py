import hashlib
import os
import random
import re
import time
from fractions import Fraction as F

import httpx
from langchain_core.prompts import ChatPromptTemplate
from openai import OpenAI
from pydantic import BaseModel, ConfigDict

from .domain import RULES, fmt, identity, parameters, proof, read_stem, solve
from .search import card, index

URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.getenv("ATHENA_MODEL", "athena:9b")


def available():
    try:
        return {
            m["name"]: m["digest"]
            for m in httpx.get(URL + "/api/tags", timeout=3)
            .raise_for_status()
            .json()["models"]
        }
    except httpx.HTTPError:
        return {}


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str
    hint: str


class Reading(BaseModel):
    model_config = ConfigDict(extra="forbid")
    method: int
    support: str
    sufficient: bool


WRITE = """Write one original, compact CAT quantitative aptitude question. Invent a distinctive concrete Indian setting with a named person, place or business. Use natural concise wording. Recast this mathematical blueprint in natural English. Keep exactly its numbers in the same order, units, conditions and requested unknown. Use digits for the given values and spell out general words such as two. No new quantities. Include one short hint of at most twelve words identifying the principle, without numbers or revealing the answer. Plain text. {instruction}
Blueprint: {blueprint}
Optional reference notes: {notes}
Editorial focus: {focus}"""
READ = """Read only the student question. Select the matching method number in the list or -1. For a solvable question set sufficient=true. Copy a short phrase verbatim from the question as support, including the same capitalization.
Methods: {catalog}
Question: {stem}"""


def llm(template, values, schema, model, seed):
    prompt = (
        ChatPromptTemplate.from_messages([("human", template)])
        .format_messages(**values)[0]
        .content
    )
    hosted = model.startswith("openai:")
    if hosted and (
        os.getenv("ENABLE_HOSTED") != "yes" or not os.getenv("OPENAI_API_KEY")
    ):
        raise ValueError("Hosted inference disabled")
    client = (
        OpenAI(timeout=120, max_retries=1)
        if hosted
        else OpenAI(base_url=URL + "/v1", api_key="local", timeout=120, max_retries=1)
    )
    start = time.monotonic()
    with client:
        result = client.chat.completions.create(
            model=model.removeprefix("openai:"),
            messages=[{"role": "user", "content": prompt}],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": schema.__name__,
                    "strict": True,
                    "schema": schema.model_json_schema(),
                },
            },
            **(
                {}
                if hosted
                else {
                    "temperature": 0.52
                    if schema == Draft or schema.__name__ == "AuthorPlan"
                    else 0,
                    "seed": seed,
                    "max_tokens": 450,
                    "extra_body": {"think": False, "reasoning_effort": "none"},
                }
            ),
        )
    raw = result.choices[0].message.content
    trace = {
        "prompt": prompt,
        "prompt_hash": hashlib.sha256(prompt.encode()).hexdigest(),
        "response": raw,
        "seconds": round(time.monotonic() - start, 3),
        "tokens": result.usage.total_tokens if result.usage else None,
    }
    return schema.model_validate_json(raw), trace


def extract(stem, model):
    catalog = " | ".join(f"{i} {r.name}" for i, r in enumerate(RULES))
    reading, trace = llm(READ, {"catalog": catalog, "stem": stem}, Reading, model, 1)
    return dict(
        **reading.model_dump(),
        givens=[int(x) for x in re.findall(r"\d+", stem) if len(x) < 9],
        relation="other",
    ), trace


def choice_set(i, args, seed):
    rng = random.Random(seed)
    a, b, c, d = map(F, [*args, *([0] * (4 - len(args)))])
    result, _ = solve(i, args)
    errors = [
        lambda: [60 * a / b, 60 * a / b - c, a + c],
        lambda: [60 * a / abs(b - c), 60 * a / b, 60 * a / c],
        lambda: [(a + b) / 2, a, b],
        lambda: [a * b / (c - a) + b, a * b / c, c * b / (c - a)],
        lambda: [(c / 60) / (1 / d - 2 / (a + b)), d * c / 60, result / 2],
        lambda: [abs(b - d) / 60 / (1 / a - 1 / c), a * b / 60, c * d / 60],
        lambda: [(a + c) * b / 100, a * b / 100, a + c],
        lambda: [c * b / (a + b), c * a / b, c / (a + b)],
        lambda: [a * b / c, a * (b - c) / 100, a * c / b],
        lambda: [c - result, c * d / b, c * d / 100],
        lambda: [a - 2 * b, a - b, a - result],
        lambda: [c * (a - b) / a, c, c + 100 * b / a],
        lambda: [a * b / 100, a, a * (100 + b) / 100],
        lambda: [a * (100 - b) / 100, a, a * (100 + b) / 100],
        lambda: [a * (100 - b - c) / 100, a * (100 - b) / 100, a * (100 - c) / 100],
        lambda: [a - b, a * b / 100, a + b],
        lambda: [F(0), a * (c - b) / 100, a * c / 100],
        lambda: [
            a * (100 + d) / (100 - b - c),
            a * (100 + d) / (100 - b),
            a * (100 + d) / 100,
        ],
    ]
    distractors = []
    for n in [
        *errors[i](),
        result * F(3, 4),
        result * F(5, 4),
        result * F(4, 5),
        result * F(6, 5),
    ]:
        if n >= 0 and n != result and n not in distractors:
            distractors.append(n)
    options = distractors[:3] + [result]
    rng.shuffle(options)
    return [fmt(x) for x in options], options.index(result)


def explanation(i, args):
    result, formula = solve(i, args)
    r = RULES[i]
    return [r.method, f"{formula} = {fmt(result)} {r.unit}", "Pitfall — " + r.trap]


def parse_option(raw, unit):
    m = re.fullmatch(r"\s*([+-]?\d{1,12}(?:[./]\d{1,12})?)\s*([a-zA-Z/%]*)\s*", raw)
    if not m:
        raise ValueError()
    scale = {unit: F(1), "": F(1)}
    if unit in ("kg", "km", "L"):
        scale[{"kg": "g", "km": "m", "L": "mL"}[unit]] = F(1, 1000)
    if unit == "min":
        scale["h"] = F(60)
    return F(m[1]) * scale[m[2]]


def audit(item, bank):
    if item.get("pipeline") == 2:
        from .author import verify

        return verify(item, bank)
    i = item["rule"]
    args = tuple(item["args"])
    stem = item["stem"].strip()
    flags = []
    witnesses = []
    recovered = read_stem(stem)
    if not recovered:
        reading = item.get("reading", {})
        seen = [int(x) for x in re.findall(r"\d+", stem) if len(x) < 9]
        if (
            not reading
            or item.get("read_hash") != hashlib.sha256(stem.encode()).hexdigest()
        ):
            flags.append("Unverified wording")
        else:
            if not reading["sufficient"]:
                flags.append("Check sufficiency")
            if not reading["support"] or reading["support"] not in stem:
                flags.append("Unsupported inference")
            if seen != reading["givens"] or reading["method"] != i:
                flags.append("Constraint drift")
            relation = reading["relation"]
            if i == 4:
                text = stem.lower()
                if re.search(
                    r"equal (?:driving |travel )?times?|same (?:amount of )?time", text
                ):
                    relation = "time"
                elif re.search(r"equal (?:distance|length)", text):
                    relation = "distance"
                elif not re.search(
                    r"equal (?:distances?|lengths?)|same distance|half(?:way)?\b|equidistant",
                    text,
                ):
                    relation = "missing"
            recovered = (i, tuple(seen), relation)
    if recovered:
        method, numbers, relation = recovered
        if method != i or numbers != args:
            flags.append("Constraint drift")
        elif i == 4 and relation not in ("time", "distance", "missing"):
            flags.append("Unverified wording")
        else:
            witnesses = proof(i, numbers, relation)
            if len(witnesses) > 1:
                flags.append("Missing condition")
            if not witnesses:
                flags.append("No unique proof")
            if i == 4 and relation == "time":
                flags.append("Constraint drift")
    percentages = len(re.findall(r"\d+\s*(?:%|per\s*cent\b)", stem, re.I))
    if percentages != RULES[i].text.count("%"):
        flags.append("Percentage unit mismatch")
    if i == 14 and not re.search(
        r"marked|listed|sticker|original|tagged|price tag", stem, re.I
    ):
        flags.append("Unclear price base")
    if i == 15 and not re.search(
        r"(units?|quantit(?:y|ies)|volume|number of (?:items|products))", stem, re.I
    ):
        flags.append("Unclear volume base")
    if i == 1 and not re.search(r"simultaneous|same time|together", stem, re.I):
        flags.append("Unclear start time")
    if i == 5 and not re.search(
        r"same (?:departure )?time|fixed departure", stem, re.I
    ):
        flags.append("Unclear departure time")
    if i == 2 and not re.search(
        r"same route|same road|same path|equal distance|same distance|retraces",
        stem,
        re.I,
    ):
        flags.append("Unclear return distance")
    value, _ = solve(i, args)
    if len(witnesses) == 1 and witnesses[0] != value:
        flags.append("Solver mismatch")
    try:
        options = [parse_option(x, RULES[i].unit) for x in item["options"]]
        if len(options) != 4 or len(set(options)) != 4:
            flags.append("Equivalent options")
        if options.count(value) != 1 or options[item["key"]] != value:
            flags.append("Wrong key")
    except (ValueError, KeyError, IndexError, ZeroDivisionError):
        flags.append("Invalid option")
    if item["steps"] != explanation(i, args):
        flags.append("Explanation mismatch")
    if item.get("evidence"):
        cards = item["evidence"].get("cards", [])
        if card(i) not in cards or any(
            c not in [card(j) for j in range(len(RULES))] for c in cards
        ):
            flags.append("Reference mismatch")
    elif item.get("mode") and item["mode"] != "Off":
        flags.append("Missing reference")
    near = None
    if bank:
        near = index().nearest(stem, [b["stem"] for b in bank])
        if any(
            (b["rule"] == i and tuple(b["args"]) == args)
            or words_key(b["stem"]) == words_key(stem)
            for b in bank
        ):
            flags.append("Duplicate")
        elif near["score"] >= 0.985:
            flags.append("Similar wording")
    return {
        "flags": list(dict.fromkeys(flags)),
        "witnesses": [fmt(n) for n in witnesses],
        "nearest": near,
    }


def words_key(text):
    return re.sub(r"\W", "", text.lower())


def generate(i, seed, model=MODEL, mode="Rerank", focus="", args=None, **kw):
    from .author import compose

    return compose(i, seed, model, mode, focus, args, **kw)


def legacy_generate(i, seed, model=MODEL, mode="Hybrid", focus="", args=None):
    r = RULES[i]
    topic, level = identity(i)
    args = args or parameters(i, seed)
    original = r.render(args)
    evidence = index().search(r.name + " " + original, mode) if mode != "Off" else None
    cards = evidence["cards"] if evidence else []
    draft, writer = llm(
        WRITE,
        {
            "instruction": "Preserve the phrase 'equal distance'." if i == 4 else "",
            "blueprint": original,
            "notes": " ".join(x["method"] for x in cards),
            "focus": focus,
        },
        Draft,
        model,
        seed,
    )
    stem = draft.question.strip()
    reading, reader = extract(stem, model)
    choices, key = choice_set(i, args, seed)
    item = dict(
        rule=i,
        args=args,
        topic=topic,
        level=level,
        skill=r.name,
        unit=r.unit,
        stem=stem,
        options=choices,
        key=key,
        hint=draft.hint,
        steps=explanation(i, args),
        evidence=evidence,
        reading=reading,
        read_hash=hashlib.sha256(stem.encode()).hexdigest(),
        seed=seed,
        model=model,
        mode=mode,
        trace={"writer": writer, "reader": reader, "digest": available().get(model)},
    )
    item["checks"] = audit(item, [])
    return item
