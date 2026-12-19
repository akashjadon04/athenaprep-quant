import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { api, levels, topics } from "./api";
type Entry = {
  record: number;
  stem: string;
  level: string;
  topic: string;
  skill: string;
  key: number;
  options: string[];
  unit: string;
  solution: string[];
  verification: string;
  difficulty_basis: string;
  raw_record: string;
};
export function Study() {
  const [level, L] = useState("All levels"),
    [topic, T] = useState("All topics"),
    [find, F] = useState("");
  const { data: rows, error } = useQuery({
    queryKey: ["study"],
    queryFn: () => api<Entry[]>("study"),
  });
  if (!rows) return <p>{error?.message || "Opening worked questions…"}</p>;
  const items = rows.filter(
    (q) =>
      (level === "All levels" || q.level === level) &&
      (topic === "All topics" || q.topic === topic) &&
      (q.skill + " " + q.stem)
        .toLowerCase()
        .includes(find.trim().toLowerCase()),
  );
  function save() {
    const a = document.createElement("a");
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(items, null, 2)], { type: "application/json" }),
    );
    a.href = url;
    a.download = "athena-evaluation-" + items.length + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <div className="study benchmark">
      <div className="row">
        <h2>
          Worked questions · {items.length} of {rows.length}
        </h2>
        <button onClick={save} disabled={!items.length}>
          <Download />
          Download selection
        </button>
      </div>
      <p>
        Curated evaluation copies with solutions. Includes reference-assisted
        drafts and copy edits. Academic approval is pending.
      </p>
      <div className="study-filters">
        <input
          aria-label="Find a worked question"
          value={find}
          onChange={(e) => F(e.target.value)}
          placeholder="Search by method or wording"
        />
        <select
          aria-label="Study topic"
          value={topic}
          onChange={(e) => T(e.target.value)}
        >
          {["All topics", ...topics, "New methods"].map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <select
          aria-label="Study level"
          value={level}
          onChange={(e) => L(e.target.value)}
        >
          {["All levels", ...levels].map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
      </div>
      {items.map((q) => (
        <details key={q.record}>
          <summary>
            {String(q.record + 1).padStart(2, "0")} · {q.skill} · {q.level}
          </summary>
          <p className="question">{q.stem}</p>
          <div className="proof-pills">
            {q.options.map((o, j) => (
              <span key={j} className={q.key === j ? "pass" : ""}>
                {"ABCD"[j]} · {o} {q.unit}
              </span>
            ))}
          </div>
          <div className="entry">
            <b>Solution · Option {"ABCD"[q.key]}</b>
            {q.solution.map((s, i) => (
              <p key={i}>{s}</p>
            ))}
          </div>
          <div className="report-note">
            <b>
              {q.level} · {q.difficulty_basis}
            </b>
            <p>
              {q.verification} · {q.raw_record}
            </p>
          </div>
        </details>
      ))}
      {!items.length && (
        <p>No matching questions. Clear the search or widen the filters.</p>
      )}
    </div>
  );
}
