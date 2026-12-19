import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ShieldCheck,
  BookOpen,
  FlaskConical,
  Download,
  Layers3,
} from "lucide-react";
import { HardRun, type HardReport } from "./hard";
import { Gauge } from "lucide-react";
import { api } from "./api";

type Snapshot = {
  usable: boolean;
  correct: boolean;
  clear: boolean;
  level: string | null;
  answer: number | null;
  read: number | null;
  flags: string[];
  issues: Record<string, string>;
  steps: string[];
  stem: string | null;
  calls: number;
};
type Draft = {
  id: number;
  skill: string;
  level: string;
  why: string;
  expected: string;
  brief: string;
  original: Snapshot;
  revised: Snapshot;
};
type Audit = {
  id: number;
  case: string | null;
  reason: string;
  level: string;
  original: string[];
  revised: string[];
  stem: string;
  expected: string;
  unit: string;
  key: number;
  options: string[];
  steps: string[];
};
type Paper = {
  id: number;
  year: number;
  skill: string;
  trap: string;
  calculation: string;
  expected: number;
  stem: string | null;
  brief: string;
  correct: boolean;
  answer: number | null;
  nearest: string;
  retrieved: boolean;
  flags: string[];
  steps: string[];
};
type Summary = Record<"original" | "revised", Record<string, number>>;
type Report = {
  hard: HardReport;
  inspection: { rows: Audit[]; stats: Summary };
  atlas: { rows: Draft[]; stats: Summary };
  reserve: { rows: Draft[]; stats: Summary };
  papers: { rows: Paper[]; correct: number; retrieved: number };
};
const tabs = [
  ["inspection", "Release checks", ShieldCheck],
  ["hard", "Hard batch", Gauge],
  ["reserve", "Final blind set", FlaskConical],
  ["atlas", "Development", Layers3],
  ["papers", "CAT papers", BookOpen],
] as const;
const source = {
  2024: "https://online.2iim.com/CAT-question-paper-pdf/CAT%202024%20QUANT%20Slot-2.pdf",
  2023: "https://online.2iim.com/CAT-question-paper-pdf/CAT%202023%20QUANT%20Slot-2%20%281%29.pdf",
};
function Split({
  stats,
  fields,
}: {
  stats: Summary;
  fields: [string, string, number | null][];
}) {
  return (
    <div className="paired">
      {fields.map(([key, label, base]) => {
        const a = stats.original[key],
          b = stats.revised[key];
        return (
          <div key={key}>
            <span>{label}</span>
            <div>
              <samp>{a}</samp> →{" "}
              <b>
                {b}
                {base !== null && <small> / {base}</small>}
              </b>
            </div>
            {base !== null && (
              <div className="spark-bars">
                {[a, b].map((v, i) => (
                  <i key={i} style={{ width: (100 * v) / base + "%" }} />
                ))}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
function Steps({ steps }: { steps: string[] }) {
  return (
    <ol>
      {steps.map((s, i) => (
        <li key={i}>{s}</li>
      ))}
    </ol>
  );
}
function OpenResults({
  report,
  errors,
}: {
  report: Report["reserve"];
  errors: boolean;
}) {
  const n = report.rows.length,
    s = report.stats.revised;
  return (
    <>
      <Split
        stats={report.stats}
        fields={[
          ["usable", "Usable drafts", n],
          ["correct", "Correct keys", n],
          ["matches", "Difficulty agreement", n],
          ["explanation", "Explanation defects", null],
        ]}
      />
      <p>
        {s.produced} drafts from {n} requests · {s.wrong_clear} wrong keys in{" "}
        {s.clear} unflagged drafts · {s.calls} model calls including the shared
        baseline · Macro F1 {s.macro_f1}. Every missing draft counts as a miss.
      </p>
      <p>
        Each writer received a brief without a solution, answer or difficulty.
        The same model read the resulting question separately. Offline
        arithmetic and an assistant review graded both versions. Open drafts
        stay outside releases.
      </p>
      {report.rows
        .filter(
          (r) => !errors || !r.revised.usable || r.revised.level !== r.level,
        )
        .map((r) => (
          <details key={r.id}>
            <summary>
              <strong>
                {r.id + 1} · {r.skill}
              </strong>
              <span className={r.revised.usable ? "good" : "bad"}>
                {r.revised.usable ? "Usable" : "Needs work"} ·{" "}
                {r.revised.level || "No draft"}
              </span>
            </summary>
            <p>{r.brief}</p>
            <p>
              <strong>
                Reference {r.expected} · {r.level}
              </strong>{" "}
              · {r.why}
            </p>
            <div className="compare-copy">
              {(["original", "revised"] as const).map((k) => {
                const d = r[k];
                return (
                  <div key={k}>
                    <b>
                      {k === "original" ? "Baseline" : "Candidate"} · {d.calls}{" "}
                      calls · {d.level || "Unrated"}
                    </b>
                    <p>{d.stem}</p>
                    {d.answer !== null && (
                      <p>
                        Writer {d.answer} · Reader {d.read}
                      </p>
                    )}
                    {[...d.flags, ...Object.values(d.issues)].map((f, j) => (
                      <p key={j} className="bad">
                        {f}
                      </p>
                    ))}
                    <Steps steps={d.steps} />
                  </div>
                );
              })}
            </div>
          </details>
        ))}
    </>
  );
}
export function Evidence({ hard = false }: { hard?: boolean }) {
  const { data: d, error } = useQuery({
    queryKey: ["field-study"],
    queryFn: () => api<Report>("field-study"),
  });
  const [tab, T] = useState<keyof Report>(hard ? "hard" : "inspection"),
    [errors, F] = useState(false);
  if (!d) return <p>{error?.message || "Opening the score sheets…"}</p>;
  function download() {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(d?.[tab], null, 2)], {
        type: "application/json",
      }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "athenaprep-" + tab + ".json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <div className="evidence">
      <div className="row">
        <h2>What survives verification?</h2>
        <button onClick={download} disabled={!d[tab]}>
          <Download />
          Save results
        </button>
      </div>
      <div className="baseline-line">
        <b>Earlier evidence</b>
        <span>36/36 supported keys</span>
        <span>9/12 new types usable</span>
        <span>2/6 unrelated queries held</span>
        <span>Retrieval +1 / −1</span>
        <span>84 curated examples</span>
      </div>
      <div className="evidence-nav">
        {tabs.map(([k, title, Icon]) => (
          <button
            aria-pressed={tab === k}
            key={k}
            onClick={() => {
              T(k);
              F(false);
            }}
          >
            <Icon />
            {title}
          </button>
        ))}
      </div>
      {!d[tab] ? (
        <p>Results are unavailable for this run.</p>
      ) : (
        <>
          <div className="row">
            <h3>
              {tab === "inspection"
                ? "Same 24 items and 12 deliberate defects"
                : tab === "hard"
                  ? "48 Hard drafts · Docker queue"
                  : tab === "papers"
                    ? "Adapted conditions · Slot 2, 2023 and 2024"
                    : tab === "atlas"
                      ? "48 briefs · Development set"
                      : "36 additional briefs · Held out"}
            </h3>
            <label>
              <input
                type="checkbox"
                checked={errors}
                onChange={(e) => F(e.target.checked)}
              />
              {tab === "inspection"
                ? "Defects only"
                : tab === "hard"
                  ? "Held only"
                  : tab === "papers"
                    ? "Misses only"
                    : "Issues or level misses"}
            </label>
          </div>
          {tab === "inspection" ? (
            <>
              <Split
                stats={d.inspection.stats}
                fields={[
                  ["valid_pass", "Valid items passed", 24],
                  ["held", "Defects held", 12],
                  ["wrong", "Wrong keys passed", null],
                  ["explanation_escapes", "False steps passed", null],
                ]}
              />
              <p>
                The baseline and candidate saw the same rendered items. A pass
                advances an item to human review. Open a defect to compare the
                reasons.
              </p>
              {[
                ...d.inspection.rows.slice(24),
                ...d.inspection.rows.slice(0, 24),
              ]
                .filter((q) => !errors || q.case)
                .map((q, i) => (
                  <details key={i}>
                    <summary>
                      <strong>
                        {q.case
                          ? q.case.replaceAll("_", " ")
                          : "Item " + (q.id + 1) + " · " + q.level}
                      </strong>{" "}
                      <span className={q.revised.length ? "bad" : "good"}>
                        {q.revised[0] || "Passed"}
                      </span>
                    </summary>
                    <p>{q.stem}</p>
                    <p>{q.reason}</p>
                    <p>Baseline · {q.original.join(" · ") || "Passed"}</p>
                    <p>Candidate · {q.revised.join(" · ") || "Passed"}</p>
                    {!q.case && (
                      <>
                        <p>
                          Answer {"ABCD"[q.key]} · {q.options[q.key]} {q.unit}
                        </p>
                        <Steps steps={q.steps} />
                      </>
                    )}
                  </details>
                ))}
            </>
          ) : tab === "hard" ? (
            <>
              <p className="batch-note">
                The first run filled 42 of 48 slots. Six exhausted the
                commission combinations. The repeat below used the expanded set
                on the same database.
              </p>
              <HardRun report={d.hard} errors={errors} />
            </>
          ) : tab === "papers" ? (
            <>
              <p>
                {d.papers.correct} of 10 proposed numerical answers matched the
                separate calculations. The similarity threshold returned a
                reference for {d.papers.retrieved} prompts. None of these ten
                exact targets has a supported proof. These exercises use
                paraphrased facts and integer units. This is a development
                diagnostic, separate from the official exam.
              </p>
              {d.papers.rows
                .filter((q) => !errors || !q.correct || q.flags.length)
                .map((q) => (
                  <details key={q.id}>
                    <summary>
                      <strong>
                        {q.year} · {q.skill}
                      </strong>
                      <span className={q.correct ? "good" : "bad"}>
                        {q.correct ? "Key matches" : "Check required"}
                      </span>
                    </summary>
                    <p>{q.brief}</p>
                    <p>Trap · {q.trap}</p>
                    <p>
                      {q.calculation} → {q.expected} · Writer{" "}
                      {q.answer ?? "unavailable"}
                    </p>
                    <p>
                      Closest reference · {q.nearest} ·{" "}
                      {q.retrieved ? "Above" : "Below"} threshold
                    </p>
                    <p>{q.flags.join(" · ")}</p>
                    <Steps steps={q.steps} />
                    <a
                      href={source[q.year as keyof typeof source]}
                      target="_blank"
                      rel="noreferrer"
                    >
                      View source paper ↗
                    </a>
                  </details>
                ))}
            </>
          ) : (
            <OpenResults key={tab} report={d[tab]} errors={errors} />
          )}
        </>
      )}
    </div>
  );
}
