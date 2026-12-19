import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Activity, ChevronDown } from "lucide-react";
import { api } from "./api";
type Trial = {
  slot: number;
  status: string;
  attempts: {
    stem: string;
    choices: string[];
    steps: string[];
    expected: string;
    correct: boolean;
    proposed: number;
    flags: string[];
    unit: string;
    topic: string;
    reason: string;
  }[];
};
export type Qualification = {
  assigned: number;
  completed: number;
  first_clear: number;
  clear: number;
  correct: number;
  drafts: number;
  seconds: number;
  rows: Trial[];
  progress: Record<string, number>;
  errors?: string[];
};
export function RunCheck({ record }: { record?: Qualification }) {
  const { data } = useQuery({
    queryKey: ["qualification"],
    queryFn: () => api<Qualification | null>("qualification"),
    enabled: !record,
    refetchInterval: (q) =>
      q.state.data && !q.state.data.errors ? 4500 : false,
  });
  const [expanded, X] = useState(false);
  const [selected, S] = useState<number>();
  const r = record || data;
  if (!r) return null;
  const row = r.rows.find((q) => q.slot === selected) || r.rows.at(-1);
  const item = row?.attempts.at(-1);
  return (
    <section className="qualification">
      <button
        className="observe"
        aria-expanded={expanded}
        onClick={() => X(!expanded)}
      >
        <Activity />
        <b>Hard · {r.assigned} questions</b>
        <span>
          {r.completed} / {r.assigned} complete
        </span>
        <progress value={r.completed} max={r.assigned} />
        <span>
          {r.correct} keys match · {r.clear} clear
        </span>
        <ChevronDown />
      </button>
      {expanded && (
        <div className="qual-detail">
          <h2>
            {r.errors ? "Saved results" : "In progress"} · three batches of 40
          </h2>
          <p>
            Two local workers · {r.drafts} drafts · {r.first_clear} clear on
            first attempt · {r.completed - r.clear} held ·{" "}
            {r.progress.failed || 0} failed. Each question gets a separate
            calculation from its displayed wording. Human grading is pending.
          </p>
          <div className="tracegrid">
            {Array.from({ length: r.assigned }, (_, j) => {
              const q = r.rows.find((x) => x.slot === j + 1);
              return (
                <button
                  type="button"
                  key={j}
                  disabled={!q}
                  className={
                    !q
                      ? ""
                      : q.status === "held"
                        ? "hold"
                        : q.attempts.length > 1
                          ? "revised"
                          : "clear"
                  }
                  aria-label={"Inspect Hard question " + (j + 1)}
                  aria-pressed={row?.slot === j + 1}
                  onClick={() => S(j + 1)}
                >
                  {j + 1}
                </button>
              );
            })}
          </div>
          <p>
            <small>
              Teal · first attempt &nbsp; Violet · rewritten after a collision
              &nbsp; Amber · held
            </small>
          </p>
          {row && item && (
            <article>
              <h3>
                #{row.slot} · {item.topic} ·{" "}
                {item.flags.join(" · ") || "Ready for review"}
              </h3>
              <p className="question">{item.stem}</p>
              <div className="proof-pills">
                {item.choices.map((v, j) => (
                  <span
                    key={j}
                    className={
                      j === item.proposed && item.correct ? "pass" : ""
                    }
                  >
                    {"ABCD"[j]} · {v} {item.unit}
                  </span>
                ))}
              </div>
              <p>
                Calculated independently · {item.expected} {item.unit}.{" "}
                {item.reason}
              </p>
              <details>
                <summary>Solution and previous attempts</summary>
                {item.steps.map((s, i) => (
                  <p key={i}>{s}</p>
                ))}
                {row.attempts.slice(0, -1).map((a, i) => (
                  <p key={i}>
                    {a.flags.join(", ")} · {a.stem}
                  </p>
                ))}
              </details>
            </article>
          )}
        </div>
      )}
    </section>
  );
}
