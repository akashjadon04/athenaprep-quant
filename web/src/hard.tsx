import { useLayoutEffect, useRef, useState } from "react";
import { gsap } from "gsap";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { topics } from "./api";
type RecordItem = {
  id: number;
  slot_id: number;
  stem: string;
  topic: string;
  level_reason: string;
  unit: string;
  steps: string[];
  options: string[];
  key: number;
  flags: string[];
  witnesses: string[];
  verified: boolean;
  skill: string;
  variant: number;
  tokens: number[];
};
export type HardReport = {
  rows: RecordItem[];
  seconds: number;
  peak: number;
  calls: number;
  verified: number;
  config: { model: string };
};
export function HardRun({
  report,
  errors,
}: {
  report: HardReport;
  errors: boolean;
}) {
  const visible = report.rows
    .filter((x) => !errors || !x.verified)
    .sort(
      (a, b) =>
        topics.indexOf(a.topic) - topics.indexOf(b.topic) ||
        a.slot_id - b.slot_id,
    );
  const [id, select] = useState<number | null>(null);
  const current = visible.find((q) => q.id === id) ?? visible[0];
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    if (!current || matchMedia("(prefers-reduced-motion: reduce)").matches)
      return;
    const ctx = gsap.context(() => {
      gsap.from(".hard-strip button", {
        y: 4,
        opacity: 0.35,
        stagger: 0.007,
        duration: 0.35,
        ease: "power3.out",
        clearProps: "opacity,transform",
      });
    }, ref);
    return () => ctx.revert();
  }, [errors]);
  if (!current) return <p>No held questions in this run.</p>;
  const index = visible.indexOf(current);
  return (
    <div className="hard-record" ref={ref}>
      <p>
        {report.verified} of 48 routed to review · {report.calls} local model
        calls · {report.peak} workers · {report.seconds.toFixed(1)} seconds.
        These are controlled variations across eight targets. Difficulty follows
        the solution path and awaits expert grading.
      </p>
      {topics.map((topic) => (
        <div className="hard-strip" key={topic}>
          <b>{topic}</b>
          <div>
            {visible
              .filter((q) => q.topic === topic)
              .map((q) => (
                <button
                  type="button"
                  key={q.id}
                  aria-pressed={current.id === q.id}
                  className={q.verified ? "clear" : "held"}
                  title={q.skill + " · " + (q.flags.join(" · ") || "In review")}
                  aria-label={
                    "Inspect slot " + (visible.indexOf(q) + 1) + " · " + q.skill
                  }
                  onClick={() => select(q.id)}
                >
                  {String(visible.indexOf(q) + 1).padStart(2, "0")}
                </button>
              ))}
          </div>
        </div>
      ))}
      <article key={current.id}>
        <div className="row">
          <h3>
            {current.skill} · {current.variant ? "Alternate" : "Core"}
          </h3>
          <div className="actions">
            <button
              disabled={!index}
              aria-label="Previous draft"
              onClick={() => select(visible[index - 1].id)}
            >
              <ChevronLeft />
            </button>
            <span>
              {index + 1} / {visible.length}
            </span>
            <button
              disabled={index === visible.length - 1}
              aria-label="Next draft"
              onClick={() => select(visible[index + 1].id)}
            >
              <ChevronRight />
            </button>
          </div>
        </div>
        <p className="question">{current.stem}</p>
        <div className="proof-pills">
          {current.options.map((o, i) => (
            <span
              key={i}
              className={current.witnesses.includes(o) ? "pass" : ""}
            >
              {"ABCD"[i]} · {o} {current.unit}
            </span>
          ))}
        </div>
        <p>
          <strong>
            {current.verified ? "In review" : current.flags.join(" · ")}
          </strong>{" "}
          · Proposed {"ABCD"[current.key]} · Solver{" "}
          {current.witnesses.join(" or ")} {current.unit}
        </p>
        <p>
          <b>Why Hard?</b> {current.level_reason}
        </p>
        <details>
          <summary>Worked solution</summary>
          {current.steps.map((step, i) => (
            <p key={i}>{step}</p>
          ))}
        </details>
        <small>
          {report.config.model} · {current.tokens[0]} writer tokens ·{" "}
          {current.tokens[1]} reader tokens · slot {current.slot_id}
        </small>
      </article>
    </div>
  );
}
