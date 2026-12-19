import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { api } from "./api";
type Row = {
  record: number;
  stem: string;
  key: number;
  options: string[];
  option_notes: string[];
  steps: string[];
  topic: string;
  level: string;
  answer: string;
  unit: string;
  skill: string;
  variant: number;
  blind: { value: string; level: string; note: string };
  grades: number[];
  valid: boolean;
  reader: string;
  flags: string[];
  source_hit: boolean;
};
type Result = {
  n: number;
  usable: number;
  accuracy: number;
  interval: number[];
  passed: number;
  hit: number;
  quote: number;
  reader: number;
  target: number;
  macro_f1: number;
  explanation: number;
  acceptable: number;
  defects: number;
  caught: number;
  records: Row[];
};
function save(d: Result) {
  const blob = URL.createObjectURL(
    new Blob([JSON.stringify(d, null, 2)], { type: "application/json" }),
  );
  const a = document.createElement("a");
  a.href = blob;
  a.download = "unseen-quant-report.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(blob), 1000);
}
export function Benchmark({ original }: { original: number }) {
  const { data: d, error } = useQuery({
    queryKey: ["benchmark"],
    queryFn: () => api<Result>("benchmark"),
  });
  const [filter, F] = useState("All questions");
  if (!d) return <p>{error?.message || "Loading fresh attempts…"}</p>;
  const matching = d.records.filter(
    (r) =>
      filter === "All questions" ||
      (filter === "Difficulty misses" && r.level !== r.blind.level) ||
      (filter === "Review flags" && r.flags.length > 0) ||
      (filter === "Alternate targets" && r.variant === 1) ||
      (filter === "Explanation gaps" && r.grades.some((g) => g < 2)),
  );
  return (
    <div className="benchmark">
      <div className="row">
        <h2>Unseen questions · First attempt</h2>
        <button onClick={() => save(d)}>
          <Download />
          Download evidence
        </button>
      </div>
      <p>
        Qwen3.5 4B · No retries or editorial replacements · {d.n} briefs across
        18 methods
      </p>
      <div className="score-grid">
        <div>
          <small>Usable as written</small>
          <b>
            {d.usable} / {d.n}
          </b>
          <small>{d.accuracy}% of all attempts</small>
        </div>
        <div>
          <small>Explanation quality</small>
          <b>{d.explanation} / 6</b>
          <small>{d.acceptable} meet the rubric</small>
        </div>
        <div>
          <small>Difficulty agreement</small>
          <b>
            {d.target} / {d.n}
          </b>
          <small>Macro F1 {d.macro_f1}</small>
        </div>
        <div>
          <small>Injected defects caught</small>
          <b>
            {d.caught} / {d.defects}
          </b>
          <small>Seven defect types</small>
        </div>
      </div>
      <h3>Question usability</h3>
      <div className="cohorts">
        {[
          ["Original writer", original],
          ["Constrained writer", d.accuracy],
        ].map(([name, val]) => (
          <div key={name} className="metric-row">
            <span>{name}</span>
            <progress max={100} value={val} />
            <strong>{val}%</strong>
          </div>
        ))}
      </div>
      <div className="report-note">
        <p>
          Both runs used the same model. The new questions have fresh quantities
          and targets from known families. The assistant solved the displayed
          questions before seeing their keys. The original audit saw the
          proposed answers. The runs have different wording and review
          protocols, so this comparison cannot isolate the effect of one change.
        </p>
      </div>
      <details>
        <summary>What the checks measured</summary>
        <p>
          Automatic passes {d.passed}/{d.n}. First-three method retrieval{" "}
          {d.hit}/{d.n}. Verbatim evidence spans {d.quote}/{d.n}. The reader’s
          own difficulty estimate matched the separate assessment on {d.reader}/
          {d.n}.
        </p>
        <p>
          The 95% Wilson interval for question usability is {d.interval[0]}–
          {d.interval[1]}% under an independent-trial assumption. Related
          templates make that assumption optimistic. Human academic sign-off is
          pending.
        </p>
      </details>
      <div className="actions">
        <select
          aria-label="Inspect fresh questions"
          value={filter}
          onChange={(e) => F(e.target.value)}
        >
          {[
            "All questions",
            "Difficulty misses",
            "Alternate targets",
            "Explanation gaps",
            "Review flags",
          ].map((f) => (
            <option key={f}>{f}</option>
          ))}
        </select>
        <strong>
          {matching.length} of {d.n} questions
        </strong>
      </div>
      {matching.map((r) => (
        <details key={r.record}>
          <summary>
            {r.record + 1} · {r.skill} · {r.variant ? "Alternate" : "Core"} ·{" "}
            {r.valid ? "Key confirmed" : "Review required"}
          </summary>
          <p>{r.stem}</p>
          <p>
            {r.options
              .map((o, j) => "ABCD"[j] + ". " + o + " " + r.unit)
              .join("   /   ")}
          </p>
          <p className="answer">
            Proposed key {"ABCD"[r.key]} · {r.answer} {r.unit}
          </p>
          <p>Separate solution · {r.blind.note}</p>
          <div className="entry">
            <strong>Generated solution</strong>
            {r.steps.map((s) => (
              <p key={s}>{s}</p>
            ))}
            <small>
              Correctness {r.grades[0]}/2 · Completeness {r.grades[1]}/2 ·
              Clarity {r.grades[2]}/2
            </small>
            <p>
              Requested {r.level} · Assessed {r.blind.level} · Reader {r.reader}
            </p>
          </div>
        </details>
      ))}
    </div>
  );
}
