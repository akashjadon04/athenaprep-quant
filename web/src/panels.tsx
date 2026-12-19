import { hosted } from "./api";
import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  ExternalLink,
  Eye,
  PenLine,
  ShieldCheck,
} from "lucide-react";
import * as Dialog from "@radix-ui/react-dialog";
import { api, qid, stamp, levels, type Item } from "./api";
import { Title, Badge } from "./main";
import katex from "katex";
import { ReferenceLab } from "./reference";
import { Evidence } from "./evidence";
import { Benchmark } from "./benchmark";

type DetailProps = {
  id: number;
  reviewer: boolean;
  back: () => void;
  next: () => void;
  notify: (s: string) => void;
};
export function Review(props: DetailProps) {
  const { data, error } = useQuery({
    queryKey: ["item", props.id],
    queryFn: () => api<Item>("items/" + props.id),
  });
  if (!data)
    return <div className="empty">{error?.message || "Loading revision…"}</div>;
  return <Detail {...props} q={data} key={data.digest + data.status} />;
}
function Detail({
  q,
  reviewer,
  back,
  next,
  notify,
}: DetailProps & { q: Item }) {
  const [revealed, reveal] = useState(false),
    [answer, choose] = useState(-1),
    [level, setLevel] = useState(""),
    [grades, setGrades] = useState([-1, -1, -1]),
    [busy, setBusy] = useState(false);
  const [reason, setReason] = useState(""),
    [editing, edit] = useState(false),
    [stem, setStem] = useState(q.stem),
    [key, setKey] = useState(q.key),
    [hint, setHint] = useState(q.hint),
    [opts, setOpts] = useState(q.options);
  const base = {
    digest: q.digest,
    revision: q.revision,
    reason: reason.trim(),
  };
  const flags = q.checks.flags;
  const quote = q.reading?.support || "";
  const at = quote ? q.stem.indexOf(quote) : -1;
  const passed = !flags.some((f) => f !== "Similar wording");
  const decide = async (action: string) => {
    if (base.reason.length < 3) {
      notify("Add a review note first");
      return;
    }
    setBusy(true);
    try {
      await api("items/" + q.id + "/decision", {
        ...base,
        action,
        grades,
        level: level || q.level,
        answer,
      });
      notify("Decision recorded");
      back();
    } catch (e) {
      notify(String(e));
    } finally {
      setBusy(false);
    }
  };
  const save = async (repair: boolean) => {
    if (base.reason.length < 3) {
      notify("Add a revision note first");
      return;
    }
    setBusy(true);
    try {
      await api("items/" + q.id + "/edit", {
        ...base,
        stem,
        options: opts,
        key,
        hint,
        repair,
      });
      notify("New revision checked");
      edit(false);
    } catch (e) {
      notify(String(e));
    } finally {
      setBusy(false);
    }
  };
  useEffect(() => {
    const onkey = (e: KeyboardEvent) => {
      if (
        !editing &&
        !revealed &&
        e.target === document.body &&
        "1234".includes(e.key)
      )
        choose(+e.key - 1);
    };
    window.addEventListener("keydown", onkey);
    return () => window.removeEventListener("keydown", onkey);
  }, [editing, revealed]);
  const block =
    busy ||
    !reviewer ||
    !passed ||
    answer !== q.key ||
    grades[0] !== 2 ||
    Math.min(...grades) < 0 ||
    grades.reduce((a, b) => a + b, 0) < 5 ||
    reason.trim().length < 3;
  return (
    <>
      <div className="row">
        <button className="text" onClick={back}>
          <ArrowLeft />
          Back
        </button>
        <button className="text" onClick={next}>
          Next in queue
          <ArrowRight />
        </button>
      </div>
      <Title
        title={qid(q.id)}
        description={q.topic + " · Revision " + q.revision + " · " + q.model}
      >
        <Badge s={q.status} />
        <Dialog.Root open={editing} onOpenChange={edit}>
          <Dialog.Trigger asChild>
            <button
              disabled={
                hosted && !(q.status === "held" || q.status === "review")
              }
              title={
                hosted
                  ? "Only drafts in review or held can be edited."
                  : undefined
              }
            >
              <PenLine />
              Edit revision
            </button>
          </Dialog.Trigger>
          <Dialog.Portal>
            <Dialog.Overlay className="overlay" />
            <Dialog.Content className="modal">
              <Dialog.Title>Edit {qid(q.id)}</Dialog.Title>
              <Dialog.Description>
                Saving a revision requires a fresh academic decision.{" "}
                {hosted &&
                  "Edits are compared to the verified original. Rewording or a new hint requires local revalidation."}
              </Dialog.Description>
              <button className="text" onClick={() => setStem(q.blueprint)}>
                Use verified wording
              </button>
              <label>
                Question
                <textarea
                  value={stem}
                  rows={5}
                  onChange={(e) => setStem(e.target.value)}
                />
              </label>
              <div className="optgrid">
                {opts.map((o, i) => (
                  <label key={i}>
                    {"ABCD"[i]} · {q.unit}
                    <input
                      value={o}
                      maxLength={48}
                      onChange={(e) =>
                        setOpts(
                          opts.map((x, j) => (j === i ? e.target.value : x)),
                        )
                      }
                    />
                  </label>
                ))}
              </div>
              <label>
                Correct option
                <select value={key} onChange={(e) => setKey(+e.target.value)}>
                  {opts.map((_, i) => (
                    <option key={i} value={i}>
                      {"ABCD"[i]}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Hint
                <textarea
                  value={hint}
                  onChange={(e) => setHint(e.target.value)}
                />
              </label>
              <label>
                Revision note
                <input
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                />
              </label>
              <div className="actions">
                <Dialog.Close asChild>
                  <button>Cancel</button>
                </Dialog.Close>
                {!hosted && !q.repaired && (
                  <button disabled={busy} onClick={() => save(true)}>
                    Regenerate from note
                  </button>
                )}
                <button
                  disabled={busy}
                  className="primary"
                  onClick={() => save(false)}
                >
                  {busy ? "Checking…" : "Save & check"}
                </button>
              </div>
            </Dialog.Content>
          </Dialog.Portal>
        </Dialog.Root>
      </Title>
      <div className="split review">
        <div>
          <section className="card block">
            <div className="row">
              <h2>Student view</h2>
              <code>MCQ · 1 answer</code>
            </div>
            <div className="review-stages" aria-label="Review steps">
              {["Solve", "Assess difficulty", "Inspect solution", "Decide"].map(
                (name, idx) => (
                  <span
                    key={name}
                    className={
                      idx ===
                      (revealed
                        ? answer < 0
                          ? 2
                          : 3
                        : answer < 0
                          ? 0
                          : !level
                            ? 1
                            : 2)
                        ? "current"
                        : (idx === 0 && answer >= 0) ||
                            (idx === 1 && level) ||
                            (idx === 2 && revealed)
                          ? "done"
                          : ""
                    }
                  >
                    {name}
                  </span>
                ),
              )}
            </div>
            <p className="question">
              {revealed && at >= 0 ? (
                <>
                  {q.stem.slice(0, at)}
                  <mark title="Evidence identified by the reader">{quote}</mark>
                  {q.stem.slice(at + quote.length)}
                </>
              ) : (
                q.stem
              )}
            </p>
            <div className="optgrid">
              {q.options.map((o, i) => (
                <button
                  disabled={revealed}
                  className={
                    (answer === i ? "picked " : "") +
                    (revealed && q.key === i ? "right" : "")
                  }
                  key={i}
                  onClick={() => choose(i)}
                >
                  <kbd>{"ABCD"[i]}</kbd>
                  {q.unit === "Rs"
                    ? "₹" + o
                    : q.unit === "%"
                      ? o + "%"
                      : o + " " + q.unit}
                  {revealed && q.key === i && <Check />}
                </button>
              ))}
            </div>
            {!revealed ? (
              <>
                <label>
                  Your difficulty assessment
                  <select
                    value={level}
                    onChange={(e) => setLevel(e.target.value)}
                  >
                    <option value="">Choose difficulty</option>
                    {levels.map((l) => (
                      <option key={l}>{l}</option>
                    ))}
                  </select>
                </label>
                <div className="actions">
                  <button
                    disabled={!level || answer < 0}
                    onClick={() => reveal(true)}
                    className="primary"
                  >
                    <Eye />
                    Reveal solution
                  </button>
                  <button
                    onClick={() => {
                      choose(-1);
                      setLevel("");
                      reveal(true);
                    }}
                  >
                    Inspect without grading
                  </button>
                </div>
              </>
            ) : (
              <div className="entry worked-answer">
                <h3>
                  Solution · {q.level} · Option {"ABCD"[q.key]}
                </h3>
                <p>{q.steps[0]}</p>
                {q.pipeline === 3 ? (
                  <p>{q.steps[1]}</p>
                ) : (
                  <div
                    className="formula"
                    dangerouslySetInnerHTML={{
                      __html: katex.renderToString(
                        q.steps[1]
                          .replaceAll("×", "\\times ")
                          .replaceAll("÷", "\\div ")
                          .replaceAll("−", "-")
                          .replaceAll("%", "\\%")
                          .replaceAll("²", "^2")
                          .replace(
                            / (Rs|kg|km\/h|km|L|min)$/,
                            "\\,\\mathrm{$1}",
                          ),
                        { throwOnError: false },
                      ),
                    }}
                  />
                )}
                {q.steps.slice(2).map((step) => (
                  <p key={step}>{step}</p>
                ))}
                {q.option_notes && (
                  <details>
                    <summary>Why each choice is here</summary>
                    {q.option_notes.map((n, i) => (
                      <p key={i}>
                        <strong>
                          {"ABCD"[i]} · {q.options[i]} {q.unit}
                        </strong>{" "}
                        — {n}
                      </p>
                    ))}
                  </details>
                )}
                <details>
                  <summary>Compare teaching hints</summary>
                  <strong>Editorial method note</strong>
                  <p>{q.method_hint}</p>
                  <strong>Draft hint · requires review</strong>
                  <p>{q.hint}</p>
                </details>
              </div>
            )}
          </section>
          {revealed && (
            <section className="card block">
              <h2>Academic decision</h2>
              {q.status === "review" || q.status === "held" ? (
                <>
                  {answer < 0 && (
                    <p>
                      Open the question again and solve blind to enable
                      approval.
                    </p>
                  )}
                  {["Correctness", "Completeness", "Clarity"].map((g, i) => (
                    <div key={g} className="row grade">
                      <strong>{g}</strong>
                      <div className="actions">
                        {["Missing", "Partial", "Strong"].map((l, j) => (
                          <button
                            key={l}
                            className={grades[i] === j ? "picked" : ""}
                            onClick={() =>
                              setGrades(grades.map((x, k) => (k === i ? j : x)))
                            }
                          >
                            {l}
                          </button>
                        ))}
                      </div>
                    </div>
                  ))}
                </>
              ) : null}
              <label>
                Review note
                <textarea
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  maxLength={500}
                />
              </label>
              {["review", "held"].includes(q.status) ? (
                <>
                  <small>
                    Approval requires a correct blind answer, resolved checks,
                    full correctness, 5/6 overall and a note.
                  </small>
                  <div className="actions">
                    <button
                      disabled={!reviewer || busy}
                      onClick={() => decide("rejected")}
                    >
                      Reject
                    </button>
                    <button
                      className="primary"
                      disabled={block}
                      onClick={() => decide("approved")}
                    >
                      Approve revision
                    </button>
                  </div>
                </>
              ) : (
                <button
                  onClick={() =>
                    decide(q.status === "approved" ? "withdrawn" : "review")
                  }
                  disabled={busy || !reviewer}
                >
                  {q.status === "approved" ? "Withdraw" : "Return to review"}
                </button>
              )}
            </section>
          )}
        </div>
        <div>
          <section className="card block">
            <h2>Validation evidence</h2>
            {!revealed ? (
              <p>
                Record an answer and difficulty before inspecting the proof, or
                choose inspection only.
              </p>
            ) : (
              <>
                {flags.length ? (
                  flags.map((f) => (
                    <div key={f} className="warning">
                      {f}
                    </div>
                  ))
                ) : (
                  <div className="success">
                    <ShieldCheck />
                    Automated checks passed
                  </div>
                )}
                <div className="entry">
                  <strong>
                    {q.pipeline === 3
                      ? "Server proof · exact arithmetic"
                      : hosted
                        ? "Recorded solver · Z3"
                        : "Constraint solver · Z3"}
                  </strong>
                  <small>
                    {q.validation_route === "unsupported"
                      ? "Edited wording outside verified forms"
                      : q.validation_route === "grammar"
                        ? "Exact wording match · parser took precedence"
                        : "Free-form wording · reader and rule checks"}
                  </small>
                  <p>
                    {q.checks.witnesses.length
                      ? q.checks.witnesses.join(" or ") + " " + q.unit
                      : "No certified answer"}
                  </p>
                  {q.checks.witnesses.length > 1 && (
                    <p>
                      More than one answer satisfies the wording. Specify the
                      relationship between the two legs.
                    </p>
                  )}
                </div>
                {q.pipeline >= 2 && (
                  <div className="checks-panel">
                    <strong>Option substitution</strong>
                    <div className="proof-pills">
                      {q.checks.substitution?.map((pass, i) => (
                        <span className={pass ? "pass" : ""} key={i}>
                          {"ABCD"[i]} {pass ? "fits" : "fails"}
                        </span>
                      ))}
                    </div>
                    <p>
                      {q.pipeline === 3 ? (
                        "Hard target · awaits academic grading"
                      ) : (
                        <>
                          Requested {q.target_level || q.level} · Estimated{" "}
                          {q.level} · Reader {q.reading?.level || "unrated"}
                        </>
                      )}
                    </p>
                    {q.level_reason && <p>{q.level_reason}</p>}
                    {q.checks.notes?.map((n) => (
                      <small key={n}>{n}</small>
                    ))}
                    <small>
                      {q.pipeline === 3
                        ? "This question uses a past-paper reasoning pattern."
                        : q.evidence?.pinned
                          ? "The authored reference was added after retrieval missed it."
                          : "The intended reference was retrieved in the top three."}
                    </small>
                  </div>
                )}
                {q.reading?.givens && (
                  <details
                    className="interpretation"
                    open={flags.includes("Constraint drift")}
                  >
                    <summary>
                      Reader interpretation
                      {q.validation_route === "grammar" &&
                      q.rule !== q.reading.method
                        ? " · Disagrees with parser"
                        : ""}
                    </summary>
                    <div className="method-readout">
                      <div>
                        <small>Intended method</small>
                        <strong>{q.skill}</strong>
                        <p>{q.args.join(" · ")}</p>
                      </div>
                      <div>
                        <small>Recovered method</small>
                        <strong>{q.observed_method}</strong>
                        <p>
                          {q.reading.givens.join(" · ") || "No digits found"}
                        </p>
                      </div>
                    </div>
                    <small>
                      {at >= 0
                        ? "The highlighted words support the reader’s interpretation."
                        : "The reader could not identify a supporting phrase."}
                    </small>
                  </details>
                )}
                {q.checks.nearest && (
                  <details>
                    <summary>
                      Nearest question ·{" "}
                      {(q.checks.nearest.score * 100).toFixed(1)}%
                    </summary>
                    <p>{q.checks.nearest.stem}</p>
                  </details>
                )}
                {q.evidence && (
                  <>
                    <h3>References · {q.evidence.ms.toFixed(1)} ms</h3>
                    {q.evidence.cards.map((c) => (
                      <details key={c.id}>
                        <summary>{c.name}</summary>
                        <p>{c.method}</p>
                        <a href={c.source} target="_blank" rel="noreferrer">
                          OpenStax <ExternalLink size={13} />
                        </a>
                      </details>
                    ))}
                  </>
                )}
                <small>
                  {q.pipeline === 3 ? (
                    "Server inference " + q.trace.writer.seconds + "s"
                  ) : (
                    <>
                      Writer {q.trace.writer.seconds}s · Reader{" "}
                      {q.trace.reader.seconds}s
                    </>
                  )}
                </small>
              </>
            )}
          </section>
          <section className="card block">
            <h2>Revision history</h2>
            {q.history.map((h) => (
              <div className="entry" key={h.id}>
                <strong>
                  v{h.revision} · {h.action}
                </strong>
                <small>
                  {h.actor} · {stamp(h.created)}
                </small>
                <p>{h.detail.reason}</p>
              </div>
            ))}
            {q.versions.length > 1 &&
              q.versions.slice(1).map((v) => (
                <details key={v.revision}>
                  <summary>View v{v.revision}</summary>
                  <p>{v.stem}</p>
                </details>
              ))}
            <code title={q.digest}>SHA-256 · {q.digest.slice(0, 16)}</code>
          </section>
        </div>
      </div>
    </>
  );
}

type Sample = {
  id: number;
  level: string;
  topic: string;
  skill: string;
  stem: string;
  options: string[];
  unit: string;
  steps: string[];
  key: number;
  source: string;
  edited: boolean;
};
function Samples() {
  const { data } = useQuery({
    queryKey: ["samples"],
    queryFn: () => api<Sample[]>("samples"),
  });
  if (!data) return <p>Loading samples…</p>;
  return (
    <>
      <div className="row">
        <h2>{data.length} worked examples</h2>
        <button
          onClick={() => {
            const url = URL.createObjectURL(
              new Blob([JSON.stringify(data, null, 2)], {
                type: "application/json",
              }),
            );
            const link = document.createElement("a");
            link.href = url;
            link.download = "evaluation-samples.json";
            link.click();
            setTimeout(() => URL.revokeObjectURL(url), 2000);
          }}
        >
          Save JSON
        </button>
      </div>
      <p>Curated assessment dataset · Separate from academic releases</p>
      {data.map((d) => (
        <details key={d.id}>
          <summary>
            {d.id} · {d.skill} · {d.level}
          </summary>
          <p>{d.stem}</p>
          <p>
            {d.options
              .map((o, i) => "ABCD"[i] + ". " + o + " " + d.unit)
              .join("  /  ")}
          </p>
          <strong>Option {"ABCD"[d.key]}</strong>
          {d.steps.map((t) => (
            <p key={t}>{t}</p>
          ))}
          <small>
            {d.source} · {d.edited ? "Wording revised" : "Original wording"}
          </small>
        </details>
      ))}
    </>
  );
}
type Score = {
  first: {
    file: string;
    skill: string;
    flags: string[];
    stem: string;
    target: string;
    equation: string;
    label: {
      level: number | null;
      valid: boolean;
      note: string;
      grades: number[];
    };
  }[];
  queries: {
    method: string;
    query: string;
    expected: number | null;
    ids: number[];
    accepted: boolean;
    rank: number;
  }[];
  cases: {
    kind: string;
    input: { stem: string; options: string[]; key: number; steps: string[] };
    flags: string[];
    expected: string | null;
  }[];
  comparisons: {
    rule: number;
    skill: string;
    change: number;
    seconds: number[];
    variants: {
      mode: string;
      stem: string;
      flags: string[];
      cards: string[];
      equation: string;
    }[];
  }[];
  retrieval: {
    method: string;
    hits: number;
    mrr: number;
    ms: number;
    misses: string[];
    abstain: number;
  }[];
  challenge: { kind: string; n: number; caught: number; reason: number }[];
  pairs: { wins: number; losses: number; ties: number };
  trials: { name: string; n: number; passed: number; seconds: number }[];
  rubric?: {
    matrix: number[][];
    accuracy: number;
    explanation: number;
    f1: number;
    source: string;
  };
};
import { Study } from "./study";
import { Transfer } from "./transfer";
export function Lab({ hard = false }: { hard?: boolean }) {
  const { data: d, error } = useQuery({
    queryKey: ["score"],
    queryFn: () => api<Score>("evaluation"),
  });
  const [tab, set] = useState(8);
  const [cell, selectCell] = useState<[number, number] | null>(null);
  const [group, selectGroup] = useState("All drafts");
  if (!d?.first)
    return (
      <div className="empty">{error?.message || "Loading evaluation…"}</div>
    );
  const pass = d.first.filter((x) => !x.flags.length).length;
  const filtered = d.first.filter((r) => {
    if (cell) return r.target === levels[cell[0]] && r.label.level === cell[1];
    if (group === "Missed issues") return !r.label.valid && !r.flags.length;
    if (group === "False alarms") return r.label.valid && !!r.flags.length;
    if (group === "Unrated") return r.label.level === null;
    return group === "All drafts" || r.flags.includes(group);
  });
  const method = (n: number) => "QA-" + String(n + 1).padStart(2, "0");
  return (
    <>
      <Title
        title="Evaluation lab"
        description="Frozen benchmark · Results are independent of live editorial changes."
      />
      <div className="tabs">
        <button onClick={() => set(8)} className={tab === 8 ? "picked" : ""}>
          Release evidence
        </button>
        <button onClick={() => set(5)} className={tab === 5 ? "picked" : ""}>
          Fresh test
        </button>
        <button onClick={() => set(6)} className={tab === 6 ? "picked" : ""}>
          New types
        </button>
        <button onClick={() => set(7)} className={tab === 7 ? "picked" : ""}>
          Worked bank
        </button>
        {["Original audit", "Retrieval", "Validator", "Models", "Samples"].map(
          (x, i) => (
            <button
              key={x}
              className={tab === i ? "picked" : ""}
              onClick={() => set(i)}
            >
              {x}
            </button>
          ),
        )}
      </div>
      <section className="card block lab">
        {tab === 8 ? (
          <Evidence hard={hard} />
        ) : tab === 7 ? (
          <Study />
        ) : tab === 6 ? (
          <Transfer />
        ) : tab === 5 ? (
          <Benchmark original={d.rubric?.accuracy || 0} />
        ) : tab === 4 ? (
          <Samples />
        ) : tab === 0 ? (
          <>
            <h2>
              {pass} of {d.first.length} first attempts passed automated checks
            </h2>
            {d.rubric && (
              <>
                <p>{d.rubric.source}</p>
                <div className="lab-metrics">
                  {[
                    [
                      "Usable as written",
                      d.rubric.accuracy + "%",
                      d.rubric.accuracy,
                    ],
                    [
                      "Mean explanation",
                      d.rubric.explanation + " / 6",
                      (d.rubric.explanation / 6) * 100,
                    ],
                    ["Difficulty macro F1", d.rubric.f1, d.rubric.f1 * 100],
                  ].map(([title, value, rate]) => (
                    <div key={title}>
                      <svg viewBox="0 0 56 56" aria-hidden="true">
                        <circle
                          cx="28"
                          cy="28"
                          r="22"
                          stroke="currentColor"
                          opacity=".15"
                          strokeWidth="5"
                          fill="none"
                        />
                        <circle
                          cx="28"
                          cy="28"
                          r="22"
                          pathLength="100"
                          stroke="currentColor"
                          strokeDasharray={rate + " 100"}
                          strokeLinecap="round"
                          strokeWidth="5"
                          fill="none"
                          transform="rotate(-90 28 28)"
                        />
                      </svg>
                      <div>
                        <small>{title}</small>
                        <b>{value}</b>
                      </div>
                    </div>
                  ))}
                </div>
                <h3>Difficulty agreement</h3>
                <p>
                  Select a count to inspect its drafts.{" "}
                  {d.first.filter((f) => f.label.level === null).length} could
                  not be rated.
                </p>
                <table>
                  <thead>
                    <tr>
                      <th>Target / assessed</th>
                      {levels.map((l) => (
                        <th key={l}>{l}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {d.rubric.matrix.map((r, i) => (
                      <tr key={i}>
                        <td>{levels[i]}</td>
                        {r.map((n, j) => (
                          <td key={j}>
                            <button
                              className="matrix-value"
                              disabled={!n}
                              aria-label={
                                levels[i] +
                                " target, " +
                                levels[j] +
                                " assessed, " +
                                n +
                                " drafts"
                              }
                              aria-pressed={cell?.[0] === i && cell?.[1] === j}
                              onClick={() => {
                                selectCell(
                                  cell?.[0] === i && cell?.[1] === j
                                    ? null
                                    : [i, j],
                                );
                                selectGroup("All drafts");
                              }}
                            >
                              {n}
                            </button>
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </>
            )}
            <div className="tracefilter">
              <select
                aria-label="Filter first attempts"
                value={group}
                onChange={(e) => {
                  selectGroup(e.target.value);
                  selectCell(null);
                }}
              >
                {[
                  "All drafts",
                  "Missed issues",
                  "False alarms",
                  "Unrated",
                  ...new Set(d.first.flatMap((f) => f.flags)),
                ].map((g) => (
                  <option key={g}>{g}</option>
                ))}
              </select>
              <strong aria-live="polite">
                {filtered.length} of {d.first.length} drafts
              </strong>
              {cell && (
                <button className="text" onClick={() => selectCell(null)}>
                  {levels[cell[0]]} → {levels[cell[1]]} ×
                </button>
              )}
            </div>
            {filtered.map((f) => (
              <details key={f.file}>
                <summary>
                  {f.file} · {f.skill} · {f.flags.join(", ") || "Passed"}
                </summary>
                <p>{f.stem}</p>
                <p>{f.equation}</p>
                <strong>
                  {f.label.valid ? "Usable as written" : "Needs correction"}
                </strong>
                <p>{f.label.note}</p>
                <small>
                  Correctness {f.label.grades[0]}/2 · Completeness{" "}
                  {f.label.grades[1]}/2 · Clarity {f.label.grades[2]}/2
                </small>
              </details>
            ))}
          </>
        ) : tab === 1 ? (
          <>
            <ReferenceLab />
            <h2>Earlier retrieval study</h2>
            <p>
              18 answerable queries and 6 out-of-scope cases. Expand each method
              for missed queries.
            </p>
            {d.retrieval.map((m) => (
              <details key={m.method}>
                <summary>
                  {m.method} · {m.hits}/18 hits in top 3 · MRR {m.mrr} · {m.ms}{" "}
                  ms
                </summary>
                <p>Correct abstentions {m.abstain}/6</p>
                {d.queries
                  .filter((q) => q.method === m.method)
                  .map((q) => (
                    <div className="entry" key={q.query}>
                      <strong>{q.query}</strong>
                      <p>
                        {q.expected === null
                          ? "Outside the corpus"
                          : "Expected " + method(q.expected)}{" "}
                        ·{" "}
                        {!q.accepted
                          ? "Abstained"
                          : q.rank
                            ? "Hit at rank " + q.rank
                            : "Miss"}{" "}
                      </p>
                      <small>Top three · {q.ids.map(method).join(" / ")}</small>
                    </div>
                  ))}
              </details>
            ))}
            <h3>Paired generation · Hybrid against no references</h3>
            <p>Automated pass rate comparison across the same briefs</p>
            <div className="entry">
              {d.pairs.wins} improved · {d.pairs.losses} regressed ·{" "}
              {d.pairs.ties} tied
            </div>
            {d.comparisons.map((c) => (
              <details key={c.rule}>
                <summary>
                  {c.skill} ·{" "}
                  {c.change === 0
                    ? "Tied"
                    : c.change > 0
                      ? "Improved"
                      : "Regressed"}
                </summary>
                {c.variants.map((v, j) => (
                  <div className="entry" key={v.mode}>
                    <strong>
                      {v.mode === "Off" ? "No references" : "Hybrid"} ·{" "}
                      {c.seconds[j]}s · {v.flags.join(", ") || "Passed"}
                    </strong>
                    <p>{v.stem}</p>
                    <small>
                      {v.equation}{" "}
                      {v.cards.length ? " · " + v.cards.join(" / ") : ""}
                    </small>
                  </div>
                ))}
              </details>
            ))}
          </>
        ) : tab === 2 ? (
          <>
            <h2>Single-defect challenge</h2>
            <p>
              Counts show how many cases were flagged. Flags on clean items are
              false alarms.
            </p>
            {d.challenge.map((c) => (
              <div key={c.kind} className="entry">
                <div className="row">
                  <strong>{c.kind}</strong>
                  {c.caught} / {c.n} flagged
                </div>
                <progress max={c.n} value={c.caught} />
                <small>{c.reason} correct dispositions</small>
                <details>
                  <summary>Inspect {c.n} cases</summary>
                  {d.cases
                    .filter((r) => r.kind === c.kind)
                    .map((r, j) => (
                      <div className="entry" key={j}>
                        <strong>{r.input.stem}</strong>
                        <p>
                          {r.input.options.join(" / ")} · Key{" "}
                          {String.fromCharCode(65 + r.input.key)}
                        </p>
                        <p>{r.input.steps[1]}</p>
                        <small>
                          Expected {r.expected || "pass"} · Observed{" "}
                          {r.flags.join(", ") || "pass"}
                        </small>
                      </div>
                    ))}
                </details>
              </div>
            ))}
          </>
        ) : (
          <>
            <h2>Local model trials</h2>
            {d.trials.map((m) => (
              <div key={m.name} className="entry">
                <strong>{m.name}</strong>
                <p>
                  {m.passed} of {m.n} passed · {m.seconds}s average writer and
                  reader time
                </p>
              </div>
            ))}
          </>
        )}
      </section>
    </>
  );
}
