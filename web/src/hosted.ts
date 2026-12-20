// Public prototype. Only the challenge writer talks to an inference service.
// The original evidence is read-only. All edits live in this tab.
import type { Desk, Item, RefCard } from "./api";
import type { Draft } from "./challenge";
import { sessionKey } from "./api";

const datasets = new Map<string, Promise<unknown>>();
async function read<T>(name: string): Promise<T> {
  if (!datasets.has(name))
    datasets.set(
      name,
      fetch("/studio-data/" + name + ".json")
        .then(async (r) => {
          if (!r.ok) throw Error("Cannot open " + name + " evidence");
          return r.json();
        })
        .catch((e) => {
          datasets.delete(name);
          throw e;
        }),
    );
  return (await datasets.get(name)) as T;
}
type Session = {
  changes: Record<number, Item>;
  newDrafts: Record<number, Item>;
  releases: Desk["releases"];
};
function session(): Session {
  const saved = sessionStorage.getItem(sessionKey);
  return saved
    ? JSON.parse(saved)
    : { changes: {}, newDrafts: {}, releases: [] };
}
function save(s: Session) {
  try {
    sessionStorage.setItem(sessionKey, JSON.stringify(s));
  } catch {
    throw Error(
      "Tab storage is full. Export your work before resetting this session.",
    );
  }
}
async function digest(value: unknown) {
  const buffer = new TextEncoder().encode(JSON.stringify(value));
  const bytes = await crypto.subtle.digest("SHA-256", buffer);
  return [...new Uint8Array(bytes)]
    .map((n) => n.toString(16).padStart(2, "0"))
    .join("");
}
const stamp = () => new Date().toISOString();
const canRelease = (q: Item) =>
  q.checks.flags.every((f) => f === "Similar wording");
const normalized = (text: string) =>
  text.toLowerCase().trim().replace(/\s+/g, " ");

type Printed = Pick<Item, "stem" | "key" | "options">;
type Checked = Printed & Pick<Item, "checks">;
// Keep exact user-entered fractions. Decimal comparison by binary rounding
// would make nearby values indistinguishable in an option audit.
function rational(input: string) {
  const value = input.trim();
  if (value.length > 48 || !/^[-+]?\d+(?:\.\d+|\/\d+)?$/.test(value)) return "";
  const [a, b] = value.split("/");
  const places = a.includes(".") ? a.split(".")[1].length : 0;
  const x = BigInt(a.replace(".", "")),
    y = b ? BigInt(b) : 10n ** BigInt(places);
  if (!y) return "";
  let m = x < 0n ? -x : x,
    n = y;
  while (n) [m, n] = [n, m % n];
  return x / m + "/" + y / m;
}
function checkEdit(original: Checked, edit: Printed): Item["checks"] {
  if (edit.options.length !== 4 || !edit.stem.trim())
    throw Error("Supply the question and four options");
  const { flags, witnesses, nearest } = original.checks;
  if (edit.stem !== original.stem)
    return {
      flags: ["New wording needs a fresh solver check in the local studio"],
      substitution: [],
      witnesses: [],
      nearest: null,
    };
  if (
    edit.key === original.key &&
    edit.options.every((o, i) => o === original.options[i])
  )
    return original.checks;
  const reasons = new Set(flags);
  const choices = edit.options.map(rational),
    key = rational(original.options[original.key]);
  if (
    !key ||
    !witnesses.length ||
    !original.checks.substitution?.[original.key]
  )
    reasons.add("Original solution lacks an independent option check");
  if (choices.includes("")) reasons.add("Invalid option");
  if (new Set(choices).size !== 4) reasons.add("Equivalent options");
  const substitution = choices.map((x) => !!key && x === key);
  if (substitution.filter(Boolean).length !== 1)
    reasons.add("Exactly one answer must fit");
  if (!substitution[edit.key]) reasons.add("Wrong key");
  return {
    flags: [...reasons],
    witnesses,
    nearest,
    substitution,
    notes: ["Compared with the original verified solution in this tab."],
  };
}

async function grade(answers: { record: number; answer: number }[]) {
  const pool = await read<
    Record<
      number,
      {
        key: number;
        steps: string[];
        notes: string[];
        reference: RefCard | null;
      }
    >
  >("solutions");
  if (
    !answers.length ||
    answers.length > 48 ||
    new Set(answers.map((a) => a.record)).size !== answers.length
  )
    throw Error("Invalid practice set");
  const items = answers.map(({ record, answer }) => {
    const r = pool[record];
    if (!r || ![-1, 0, 1, 2, 3].includes(answer)) throw Error("Invalid answer");
    return {
      record,
      answer,
      key: r.key,
      steps: r.steps,
      reference: r.reference,
      score: answer < 0 ? 0 : answer === r.key ? 3 : -1,
      diagnosis: answer < 0 ? "Left unanswered" : r.notes[answer],
    };
  });
  const count = (n: number) => items.filter((x) => x.score === n).length;
  return {
    items,
    total: items.reduce((sum, x) => sum + x.score, 0),
    maximum: 3 * items.length,
    correct: count(3),
    incorrect: count(-1),
    skipped: count(0),
  };
}
async function lookup(query: string) {
  const cards = await read<RefCard[]>("notes");
  function words(s: string) {
    return new Set(
      (s.toLowerCase().match(/[a-z]{4,}/g) || [])
        .filter(
          (w) =>
            ![
              "from",
              "that",
              "then",
              "this",
              "what",
              "when",
              "with",
              "each",
              "including",
              "after",
            ].includes(w),
        )
        .map((w) => w.replace(/(?:ing|s)$/, "")),
    );
  }
  const tokens = words(query);
  const ranked = cards
    .map((card) => {
      const terms = words(card.name + " " + card.method + " " + card.trap);
      return { card, hits: [...terms].filter((w) => tokens.has(w)).length };
    })
    .sort((a, b) => b.hits - a.hits);
  const best = ranked[0],
    accepted = best.hits >= 2 && best.hits > ranked[1].hits;
  return {
    match: accepted ? best.card : undefined,
    accepted,
    relevance: best.hits,
    cutoff: 2,
  };
}

type Edit = Printed & {
  digest: string;
  revision: number;
  reason: string;
  hint: string;
  repair: boolean;
  action: string;
  answer: number;
  grades: number[];
  level: string;
};
function revise(
  s: Session,
  original: Item,
  source: Item,
  change: Edit,
  editing: boolean,
  items: Item[],
) {
  if (change.digest !== source.digest || change.revision !== source.revision)
    throw Error("The question has changed. Refresh first.");
  if (change.reason.trim().length < 3) throw Error("Give a review note");
  const item = structuredClone(source);
  if (editing) {
    if (change.repair || !["review", "held"].includes(item.status))
      throw Error("Reopen the question before editing.");
    item.checks = checkEdit(original, change);
    if (change.hint !== original.hint)
      item.checks.flags = [
        ...item.checks.flags,
        "Edited hint needs local review",
      ];
    if (
      items.some(
        (q) =>
          q.id !== item.id && normalized(q.stem) === normalized(change.stem),
      )
    )
      item.checks.flags = [...item.checks.flags, "Duplicate question"];
    item.stem = change.stem;
    item.options = change.options;
    item.key = change.key;
    item.hint = change.hint;
    item.option_notes =
      original.option_notes &&
      item.options.map(
        (v) =>
          original.option_notes![original.options.indexOf(v)] ||
          "Edited choice",
      );
    item.validation_route =
      item.stem === original.stem ? original.validation_route : "unsupported";
    item.reading = item.stem === original.stem ? original.reading : undefined;
    item.status = canRelease(item) ? "review" : "held";
  } else {
    const allowed: Record<string, string[]> = {
      held: ["rejected", "approved"],
      review: ["approved", "rejected"],
      approved: ["withdrawn"],
      rejected: ["review"],
      withdrawn: ["review"],
    };
    if (!allowed[item.status]?.includes(change.action))
      throw Error("Decision no longer available");
    if (
      change.action === "approved" &&
      (!canRelease(item) ||
        change.answer !== item.key ||
        change.grades.length !== 3 ||
        change.grades[0] !== 2 ||
        change.grades.some((x) => ![0, 1, 2].includes(x)) ||
        change.grades.reduce((a, b) => a + b, 0) < 5)
    )
      throw Error(
        "Resolve flags, answer correctly and score at least 5/6 with full correctness.",
      );
    item.status =
      change.action === "review" && !canRelease(item) ? "held" : change.action;
  }
  if (editing || change.action === "review") {
    item.revision++;
    item.versions.unshift({ revision: item.revision, stem: item.stem });
  }
  item.history.unshift({
    id: Date.now(),
    actor: "Reviewer · this tab",
    action: editing ? "edited" : change.action,
    revision: item.revision,
    created: stamp(),
    detail: {
      reason: change.reason,
      ...(!editing && {
        level: change.level,
        grades: change.grades,
        answer: change.answer,
      }),
    },
  });
  s.changes[item.id] = item;
  return item;
}

async function addDraft(q: Draft, items: Item[], s: Session) {
  if (
    !q.proof.fits[q.key] ||
    q.proof.fits.filter(Boolean).length !== 1 ||
    q.options.length !== 4 ||
    new Set(q.options).size !== 4
  )
    throw Error("The draft lacks a unique verified answer.");
  if (items.some((i) => normalized(i.stem) === normalized(q.stem)))
    throw Error(
      "Already in this bank. Open the question bank or generate again.",
    );
  const id = Math.max(...items.map((i) => i.id)) + 1,
    created = stamp();
  const item: Item = {
    id,
    created,
    revision: 1,
    digest: await digest(q),
    pipeline: 3,
    model: q.inference.model,
    topic: q.topic,
    skill: q.title,
    unit: q.unit,
    level: "Hard",
    level_reason: q.why,
    stem: q.stem,
    options: q.options.map(String),
    key: q.key,
    steps: q.steps,
    hint: q.why,
    method_hint: q.proof.relation,
    rule: -1,
    args: [],
    status: "review",
    observed_method: q.title,
    validation_route: "grammar",
    blueprint: q.stem,
    evidence: null,
    checks: {
      witnesses: [String(q.options[q.key])],
      nearest: null,
      flags: [],
      substitution: q.proof.fits,
      notes: [q.proof.relation],
    },
    trace: {
      writer: { seconds: q.inference.ms / 1000 },
      reader: { seconds: 0 },
    },
    history: [
      {
        id: 1,
        created,
        actor: "Server writer",
        action: "generated",
        revision: 1,
        detail: {
          reason: "CAT " + q.year + " · " + q.anchor + " · Seed " + q.seed,
        },
      },
    ],
    versions: [{ stem: q.stem, revision: 1 }],
  };
  s.newDrafts[id] = item;
  save(s);
  return { id };
}
async function resolve(path: string, body?: unknown): Promise<unknown> {
  if (path === "models") return { models: [], default: "" };
  if (
    /^(evaluation|study|transfer|benchmark|field-study|skills|runtime|qualification|samples|practice|scope)$/.test(
      path,
    ) &&
    !body
  )
    return read(path);
  if (path === "practice/score")
    return grade((body as { answers: Parameters<typeof grade>[0] }).answers);
  if (path === "reference") return lookup((body as { query: string }).query);
  if (path === "workbench") {
    const cmd = body as Printed & { record: number; fault: string };
    const cases = await read<Record<string, Checked>>("bench-" + cmd.record);
    if (cmd.fault !== "custom") return cases[cmd.fault];
    const same = Object.values(cases).find(
      (c) =>
        c.stem === cmd.stem &&
        c.stem !== cases.clean.stem &&
        cmd.key === c.key &&
        cmd.options.every((x, i) => x === c.options[i]),
    );
    return (
      same || { ...cases.clean, ...cmd, checks: checkEdit(cases.clean, cmd) }
    );
  }
  const bank = await read<Item[]>("items");
  const s = session();
  const base = [...Object.values(s.newDrafts).reverse(), ...bank];
  const items = base.map((q) => s.changes[q.id] || q);
  if (path === "desk")
    return {
      questions: items,
      user: "reviewer",
      runs: [],
      releases: s.releases,
    };
  if (path === "drafts") return addDraft(body as Draft, items, s);
  const [group, n, action, format] = path.split("/");
  if (group === "items") {
    const i = base.findIndex((q) => q.id === Number(n));
    if (i < 0) throw Error("Unknown question");
    if (!body) return items[i];
    const q = revise(
      s,
      base[i],
      items[i],
      body as Edit,
      action === "edit",
      items,
    );
    if (action === "edit")
      q.digest = await digest([
        q.id,
        q.revision,
        q.stem,
        q.options,
        q.key,
        q.hint,
        q.steps,
      ]);
    save(s);
    return { status: q.status };
  }
  if (group === "releases") {
    const ready = items.filter((q) => q.status === "approved" && canRelease(q));
    if (path === "releases") {
      if (
        body != null &&
        (typeof body !== "object" ||
          Array.isArray(body) ||
          Object.keys(body).some((key) => key !== "ids"))
      )
        throw Error("Expected ordered question IDs");
      const byId = new Map(ready.map((q) => [q.id, q]));
      let selected = ready;
      if (body && typeof body === "object" && "ids" in body) {
        const ids = body.ids;
        if (
          !Array.isArray(ids) ||
          !ids.length ||
          new Set(ids).size !== ids.length ||
          ids.some((id) => !Number.isInteger(id) || id <= 0 || id > 2_147_483_647)
        )
          throw Error("Select distinct approved question IDs");
        selected = ids.map((id) => {
          const q = byId.get(id);
          if (!q) throw Error("One or more selected questions are not approved");
          return q;
        });
      }
      if (
        !selected.length ||
        new Set(selected.map((q) => normalized(q.stem))).size !== selected.length
      )
        throw Error("Select distinct approved questions");
      const manifest = selected.map(({ id, revision, digest }) => ({
        id,
        revision,
        digest,
      }));
      const hash = await digest(manifest);
      if (!s.releases.some((r) => r.digest === hash))
        s.releases.unshift({
          id: s.releases.length + 1,
          digest: hash,
          manifest,
          created: stamp(),
        });
      save(s);
      return { digest: hash };
    }
    const release = s.releases.find((r) => r.id === Number(n));
    if (
      !release ||
      format !== "json" ||
      !["student", "instructor"].includes(action) ||
      (await digest(release.manifest)) !== release.digest
    )
      throw Error("Invalid release");
    return release.manifest.map((m) => {
      const q = ready.find(
        (i) =>
          i.id === m.id && m.revision === i.revision && m.digest === i.digest,
      );
      if (!q) throw Error("Release withdrawn");
      const { id, stem, options, unit, key, steps, skill, level, evidence } = q;
      return {
        id,
        stem,
        options,
        unit,
        ...(action === "instructor" && {
          key,
          steps,
          skill,
          level,
          evidence,
          validation: {
            route: q.validation_route,
            witnesses: q.checks.witnesses,
            option_fits: q.checks.substitution ?? null,
            notes: q.checks.notes ?? [],
            flags: q.checks.flags,
          },
        }),
      };
    });
  }
  throw Error("This operation requires the local studio.");
}
let previous = Promise.resolve();
export function publicRequest(path: string, body?: unknown) {
  const run = () => resolve(path, body).then((data) => Response.json(data));
  if (
    !body ||
    path === "workbench" ||
    path === "reference" ||
    path === "practice/score"
  )
    return run();
  const update = previous.then(run);
  previous = update.then(
    () => {},
    () => {},
  );
  return update;
}
