import { hosted } from "./api";
import { gsap } from "gsap";
import { useState, useEffect, useRef, useLayoutEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Play,
  Clock,
  CheckCircle2,
  ArrowRight,
  Flag,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  ShieldCheck,
  FlaskConical,
  TriangleAlert,
} from "lucide-react";
import { Title } from "./main";
import { api, topics, levels, type RefCard } from "./api";
type Problem = {
  record: number;
  stem: string;
  topic: string;
  level: string;
  skill: string;
  unit: string;
  options: string[];
  variant: number;
};
type Score = {
  items: {
    record: number;
    answer: number;
    key: number;
    score: number;
    steps: string[];
    diagnosis: string;
    reference: RefCard | null;
  }[];
  maximum: number;
  total: number;
  correct: number;
  incorrect: number;
  skipped: number;
};
type Session = {
  paper: Problem[];
  answers: number[];
  end: number;
  marked: number[];
  index: number;
  result?: Score;
};
const cache = "athena-rehearsal-v2";
const display = (n: string, u: string) =>
  u === "Rs" ? "₹" + n : u === "%" ? n + "%" : n + " " + u;
function usePool() {
  return useQuery({
    queryKey: ["pool-v2"],
    queryFn: () => api<Problem[]>("practice"),
  });
}
function shuffle<T>(items: T[]) {
  const a = [...items];
  for (let n = a.length - 1; n > 0; n--) {
    const j = Math.floor(Math.random() * (n + 1));
    [a[n], a[j]] = [a[j], a[n]];
  }
  return a;
}
function Pace({ count, minutes }: { count: number; minutes: number }) {
  const budget = count ? Math.round((minutes * 60) / count) : 0;
  const ref = useRef<SVGCircleElement>(null);
  const active = useRef(0);
  useLayoutEffect(() => {
    const node = ref.current!;
    const pct = Math.min(1, minutes / 60) * 100;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      node.setAttribute("stroke-dasharray", pct + " 100");
      active.current = pct;
      return;
    }
    const clock = { value: active.current };
    const tween = gsap.to(clock, {
      value: pct,
      duration: 0.65,
      ease: "power3.out",
      onUpdate() {
        active.current = clock.value;
        node.setAttribute("stroke-dasharray", clock.value + " 100");
      },
    });
    return () => {
      tween.kill();
    };
  }, [minutes]);
  return (
    <div className="pace-clock" aria-label={budget + " seconds per question"}>
      <svg viewBox="-56 -56 112 112" aria-hidden="true">
        <circle
          r="50"
          fill="none"
          stroke="#fff8"
          strokeDasharray="1 4.236"
          strokeWidth="5"
        />
        <circle r="42" fill="#23174855" stroke="#ffffff38" strokeWidth="3" />
        <circle
          ref={ref}
          transform="rotate(-90)"
          fill="none"
          r="42"
          stroke="#ffe19b"
          strokeLinecap="round"
          pathLength="100"
          strokeDasharray="0 100"
          strokeWidth="4"
        />
      </svg>
      <div>
        <b>
          {Math.floor(budget / 60)}:{String(budget % 60).padStart(2, "0")}
        </b>
        <span>per item</span>
      </div>
    </div>
  );
}
export function Practice() {
  const { data = [], error } = usePool();
  const [topic, T] = useState("Any topic"),
    [level, L] = useState("Any level"),
    [size, N] = useState(6),
    [minutes, M] = useState(12);
  const [session, S] = useState<Session | null>(() =>
    JSON.parse(sessionStorage.getItem(cache) || "null"),
  );
  const [now, setNow] = useState(Date.now),
    [busy, B] = useState(false),
    [message, E] = useState("");
  const sending = useRef(false);
  const remaining = session
    ? Math.max(0, Math.ceil((session.end - now) / 1000))
    : 0;
  const pool = data.filter(
    (p) =>
      (topic === "Any topic" || p.topic === topic) &&
      (level === "Any level" || p.level === level),
  );
  useEffect(() => {
    if (session) sessionStorage.setItem(cache, JSON.stringify(session));
    else sessionStorage.removeItem(cache);
  }, [session]);
  useEffect(() => {
    if (!session || session.result) return;
    const h = setInterval(() => setNow(Date.now()), 500);
    return () => clearInterval(h);
  }, [session?.end, session?.result]);
  async function finish() {
    if (!session || session.result || sending.current) return;
    sending.current = true;
    B(true);
    E("");
    try {
      const result = await api<Score>("practice/score", {
        answers: session.paper.map((q, i) => ({
          record: q.record,
          answer: session.answers[i],
        })),
      });
      S({ ...session, result, index: 0 });
    } catch (e) {
      E(String(e));
    } finally {
      sending.current = false;
      B(false);
    }
  }
  useEffect(() => {
    if (session && !session.result && !remaining && !message) void finish();
  }, [remaining, session, message]);
  function begin() {
    const selected = shuffle(pool).slice(0, size);
    const start = Date.now();
    S({
      paper: selected,
      answers: selected.map(() => -1),
      index: 0,
      end: start + minutes * 60000,
      marked: [],
    });
    setNow(start);
    E("");
  }
  const i = session?.index || 0,
    q = session?.paper[i],
    result = session?.result,
    item = result?.items[i];
  return (
    <>
      <Title
        title="Practice room"
        description="Rehearse a timed set in the editorial workspace. Attempts stay separate from academic releases."
      />
      {error && <div className="warning">{error.message}</div>}
      {message && <div className="warning">{message}</div>}
      {!session ? (
        <div className="split">
          <section className="card block">
            <h2>Build your practice set</h2>
            <div className="studio-picks">
              <label>
                Topic
                <select value={topic} onChange={(e) => T(e.target.value)}>
                  {["Any topic", ...topics, "New methods"].map((t) => (
                    <option key={t}>{t}</option>
                  ))}
                </select>
              </label>
              <label>
                Difficulty
                <select value={level} onChange={(e) => L(e.target.value)}>
                  {["Any level", ...levels].map((t) => (
                    <option key={t}>{t}</option>
                  ))}
                </select>
              </label>
              <label>
                Questions
                <select value={size} onChange={(e) => N(+e.target.value)}>
                  {[3, 6, 9, 12, 18, 24, 36, 48].map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
              </label>
              <label>
                Time limit
                <select value={minutes} onChange={(e) => M(+e.target.value)}>
                  {[3, 6, 12, 20, 30, 40, 60].map((n) => (
                    <option value={n} key={n}>
                      {n} min
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <p>
              {pool.length} questions match. The session uses{" "}
              {Math.min(size, pool.length)} without replacement.
            </p>
            <button
              className="primary wide"
              style={{ marginTop: 20 }}
              onClick={begin}
              disabled={!pool.length}
            >
              <Play />
              Start timed set
            </button>
          </section>
          <section className="session-art">
            <div className="pace-intro">
              <div>
                <span className="eyebrow">Quantitative aptitude</span>
                <strong>{Math.min(size, pool.length)} questions</strong>
                <p>
                  {minutes} minutes · {3 * Math.min(size, pool.length)} possible
                  marks
                </p>
              </div>
              <Pace minutes={minutes} count={Math.min(size, pool.length)} />
            </div>
            <div className="mark-rules">
              <div>
                <b>+3</b>Correct
              </div>
              <div>
                <b>−1</b>Incorrect
              </div>
              <div>
                <b>0</b>Skipped
              </div>
            </div>
            <p>
              Flag a question and return before time runs out. After scoring,
              inspect each choice and its worked solution.
            </p>
          </section>
        </div>
      ) : (
        q && (
          <>
            {result && (
              <div className="result-row card">
                <strong>
                  {result.total} / {result.maximum} marks
                </strong>
                <span>{result.correct} correct</span>
                <span>{result.incorrect} incorrect</span>
                <span>{result.skipped} skipped</span>
                <button onClick={() => S(null)}>
                  <RotateCcw />
                  New set
                </button>
              </div>
            )}
            <div className="test-grid">
              <section className="card block">
                <div className="row">
                  <strong>
                    Question {i + 1} of {session.paper.length}
                  </strong>
                  {result ? (
                    <span
                      className={
                        "badge " + (item?.score === 3 ? "approved" : "held")
                      }
                    >
                      {item?.score === 3
                        ? "Correct"
                        : item?.score === 0
                          ? "Skipped"
                          : "Incorrect"}
                    </span>
                  ) : (
                    <button
                      disabled={busy || !remaining}
                      className={session.marked.includes(i) ? "picked" : ""}
                      onClick={() =>
                        S({
                          ...session,
                          marked: session.marked.includes(i)
                            ? session.marked.filter((n) => n !== i)
                            : [...session.marked, i],
                        })
                      }
                    >
                      <Flag />
                      {session.marked.includes(i)
                        ? "Marked"
                        : "Mark for review"}
                    </button>
                  )}
                </div>
                <p className="question">{q.stem}</p>
                <div className="optgrid">
                  {q.options.map((o, j) => (
                    <button
                      key={j}
                      className={
                        j === item?.key
                          ? "right"
                          : j === session.answers[i]
                            ? "picked"
                            : ""
                      }
                      disabled={!!result || !remaining || busy}
                      onClick={() =>
                        S({
                          ...session,
                          answers: session.answers.map((x, k) =>
                            k === i ? (x === j ? -1 : j) : x,
                          ),
                        })
                      }
                    >
                      <kbd>{"ABCD"[j]}</kbd>
                      {display(o, q.unit)}
                    </button>
                  ))}
                </div>
                <div className="row nav-test">
                  <button
                    disabled={!i || busy}
                    onClick={() => S({ ...session, index: i - 1 })}
                  >
                    <ChevronLeft />
                    Previous
                  </button>
                  <button
                    disabled={i === session.paper.length - 1 || busy}
                    onClick={() => S({ ...session, index: i + 1 })}
                  >
                    Next
                    <ChevronRight />
                  </button>
                </div>
                {item && (
                  <div className="entry">
                    <h2>Worked solution · Option {"ABCD"[item.key]}</h2>
                    <div className={item.score === 3 ? "success" : "warning"}>
                      {item.diagnosis}
                    </div>
                    {item.steps.map((s, j) => (
                      <p className={j === 1 ? "formula" : ""} key={s}>
                        {s}
                      </p>
                    ))}
                    {item.reference ? (
                      <a
                        href={item.reference.source}
                        target="_blank"
                        rel="noreferrer"
                      >
                        {item.reference.name} · Method reference
                      </a>
                    ) : (
                      <small>
                        Method · {q.skill} · Reference solution cross-checked in
                        Python
                      </small>
                    )}
                  </div>
                )}
              </section>
              <section className="card block">
                <h2>{result ? "Review answers" : "Time remaining"}</h2>
                {!result && (
                  <strong className="countdown">
                    <Clock />
                    {String(Math.floor(remaining / 60)).padStart(2, "0")}:
                    {String(remaining % 60).padStart(2, "0")}
                  </strong>
                )}
                <progress
                  aria-label="Answered questions"
                  max={session.paper.length}
                  value={session.answers.filter((a) => a >= 0).length}
                />
                <div className="navigator">
                  {session.answers.map((a, n) => (
                    <button
                      key={n}
                      disabled={busy}
                      aria-label={"Go to question " + (n + 1)}
                      onClick={() => S({ ...session, index: n })}
                      aria-current={i === n ? "step" : undefined}
                      className={
                        result
                          ? result.items[n].score === 3
                            ? "good"
                            : a >= 0
                              ? "bad"
                              : ""
                          : a >= 0
                            ? "picked"
                            : ""
                      }
                    >
                      {n + 1}
                      {session.marked.includes(n) && <i />}
                    </button>
                  ))}
                </div>
                <p>
                  {session.answers.filter((a) => a >= 0).length} answered ·{" "}
                  {session.marked.length} marked
                </p>
                {!result && (
                  <button
                    className="primary wide"
                    style={{ marginTop: 18 }}
                    disabled={busy}
                    onClick={finish}
                  >
                    {busy
                      ? "Scoring…"
                      : message
                        ? "Retry scoring"
                        : "Submit for scoring"}
                    <ArrowRight />
                  </button>
                )}
              </section>
            </div>
          </>
        )
      )}
    </>
  );
}

import { Journeys, type Journey } from "./journeys";
type Outcome = {
  trips?: Journey[];
  stem: string;
  key: number;
  unit: string;
  steps: string[];
  options: string[];
  checks: { flags: string[]; substitution: boolean[]; witnesses: string[] };
  references: RefCard[];
  compared?: string;
};
const defects: Record<string, string> = {
  clean: "Original",
  missing: "Missing condition",
  quantity: "Changed value",
  wrong_key: "Wrong key",
  equivalent: "Equivalent options",
  steps: "Broken reasoning",
  duplicate: "Duplicate",
  reference: "False reference",
  custom: "Edit your own",
};
export function Bench() {
  const { data: inventory = [], error } = usePool();
  const pool = inventory.filter((p) => p.record < 36);
  const [record, R] = useState(-1),
    [fault, F] = useState("missing");
  const current =
    pool.find((p) => p.record === record) ||
    pool.find((p) => p.skill === "Hidden distance" && !p.variant) ||
    pool[0];
  const [text, T] = useState(""),
    [key, K] = useState(0),
    [opts, O] = useState<string[]>([]);
  const [result, set] = useState<Outcome | null>(null),
    [message, E] = useState(""),
    [busy, B] = useState(false);
  const seq = useRef(0);
  function check(s: string) {
    if (!current) return;
    const n = ++seq.current;
    B(true);
    set(null);
    E("");
    api<Outcome>("workbench", {
      record: current.record,
      fault: s,
      ...(s === "custom" ? { stem: text, key, options: opts } : {}),
    })
      .then((r) => {
        if (n !== seq.current) return;
        set(r);
        if (s === "clean" && fault === "custom") {
          T(r.stem);
          K(r.key);
          O(r.options);
        }
      })
      .catch((e) => {
        if (n === seq.current) E(String(e));
      })
      .finally(() => {
        if (n === seq.current) B(false);
      });
  }
  useEffect(() => {
    if (current) check(fault === "custom" ? "clean" : fault);
  }, [current?.record, fault]);
  const flags = result?.checks.flags || [];
  return (
    <>
      <Title
        title="Validation bench"
        description={
          hosted
            ? "Explore recorded solver tests. Edit a copy to compare choices with the verified result. New wording requires a local solver check."
            : "Change a copy of a real question. Run the same checks used by the review desk without saving an edit."
        }
      />
      <section className="card block sandbox">
        <div className="row">
          <h2>
            <FlaskConical />
            Test a failure
          </h2>
          <select
            aria-label="Benchmark question"
            value={current?.record ?? -1}
            onChange={(e) => R(+e.target.value)}
          >
            {pool.map((q) => (
              <option key={q.record} value={q.record}>
                {q.record + 1} · {q.skill} · {q.variant ? "Alternate" : "Core"}
              </option>
            ))}
          </select>
        </div>
        <div className="actions">
          {Object.entries(defects).map(([k, label]) => (
            <button
              key={k}
              className={fault === k ? "picked" : ""}
              onClick={() => F(k)}
            >
              {label}
            </button>
          ))}
        </div>
      </section>
      {(message || error) && (
        <div className="warning">{message || error?.message}</div>
      )}
      {!!result?.trips?.length && (
        <Journeys trips={result.trips} restore={() => F("clean")} />
      )}
      <div className="split">
        <section className="card block">
          {fault === "custom" ? (
            <>
              <h2>Experiment with the wording</h2>
              <textarea
                rows={6}
                disabled={busy}
                aria-label="Experimental stem"
                value={text}
                onChange={(e) => {
                  T(e.target.value);
                  set(null);
                }}
              />
              {opts.map((o, i) => (
                <div key={i} className="edit-choice">
                  <input
                    disabled={busy}
                    aria-label={"Choice " + (i + 1)}
                    value={o}
                    onChange={(e) => {
                      O(opts.map((a, n) => (i === n ? e.target.value : a)));
                      set(null);
                    }}
                  />
                  <button
                    onClick={() => {
                      if (busy) return;
                      K(i);
                      set(null);
                    }}
                    className={key === i ? "picked" : ""}
                  >
                    {key === i ? "Key" : "Set key"} {"ABCD"[i]}
                  </button>
                </div>
              ))}
              <button
                className="primary wide"
                disabled={busy}
                onClick={() => check("custom")}
              >
                Run validation
              </button>
            </>
          ) : result ? (
            <>
              <div className="row">
                <h2>Test question</h2>
                <span className="badge">
                  Proposed key · {"ABCD"[result.key]}
                </span>
              </div>
              <p className="question">{result.stem}</p>
              <div className="optgrid">
                {result.options.map((o, i) => (
                  <button
                    disabled
                    key={i}
                    className={i === result.key ? "picked" : ""}
                  >
                    <kbd>{"ABCD"[i]}</kbd>
                    {display(o, result.unit)}
                  </button>
                ))}
              </div>
              {!result.trips?.length && (
                <div className="formula">{result.steps[1]}</div>
              )}
              {result.compared && <p>Comparison item · {result.compared}</p>}
              {fault === "reference" && (
                <p>
                  Supplied references ·{" "}
                  {result.references.map((c) => c.id).join(" / ")}
                </p>
              )}
              <details>
                <summary>Compare original wording</summary>
                <p>{current.stem}</p>
              </details>
            </>
          ) : (
            <p>Checking the item…</p>
          )}
        </section>
        <section className="card block">
          <h2>Validation result</h2>
          {result ? (
            <>
              <div className={flags.length ? "warning" : "success"}>
                {flags.length ? <TriangleAlert /> : <ShieldCheck />}
                {flags.length ? "Held for review" : "Passed automatic checks"}
              </div>
              {flags.map((f) => (
                <h3 key={f}>{f}</h3>
              ))}
              <div className="entry">
                <strong>Answers permitted by the wording</strong>
                <div className="witness">
                  {result.checks.witnesses.map((w) => (
                    <b key={w}>{display(w, result.unit)}</b>
                  ))}
                </div>
                {!result.checks.witnesses.length && (
                  <p>
                    No proof for the edited wording. Check missing facts,
                    unsupported phrasing or drift.
                  </p>
                )}
                {result.checks.witnesses.length > 1 && (
                  <p>
                    Both journeys fit the stated average. A choice list cannot
                    recover the missing relationship.
                  </p>
                )}
              </div>
              <div className="entry">
                <strong>Substitution against intended constraints</strong>
                {result.checks.substitution.map((pass, i) => (
                  <div className="check-line" key={i}>
                    <span>
                      {"ABCD"[i]} · {display(result.options[i], result.unit)}
                    </span>
                    {pass ? (
                      <span className="fits">
                        <CheckCircle2 />
                        Fits
                      </span>
                    ) : (
                      "Fails"
                    )}
                  </div>
                ))}
              </div>
              <small>
                Substitution tests the intended equation. Proof also requires a
                complete question.
              </small>
            </>
          ) : (
            <p>
              {busy
                ? "Running checks…"
                : "Run the edited question to update the result."}
            </p>
          )}
        </section>
      </div>
    </>
  );
}
