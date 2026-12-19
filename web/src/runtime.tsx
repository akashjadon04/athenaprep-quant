import { hosted } from "./api";
import { useLayoutEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Activity, ArrowDownToLine } from "lucide-react";
import { gsap } from "gsap";
import { api } from "./api";

type Lane = {
  admitted: number;
  running: number;
  finished: number;
  passed: boolean;
  item: number | null;
};
type Trial = {
  label: string;
  model: string;
  n: number;
  seconds: number;
  p95: number;
  peak: number;
  calls: number;
  verified: number;
  records: Lane[];
};
export function Runtime() {
  const { data, error } = useQuery({
    queryKey: ["runtime"],
    queryFn: () => api<Trial[]>("runtime"),
    staleTime: 60000,
  });
  const [index, choose] = useState(0),
    [focus, pin] = useState(0);
  const plot = useRef<HTMLDivElement>(null);
  const [round, setRound] = useState(0);
  const run = data?.[2 * round + index];
  useLayoutEffect(() => {
    const el = plot.current;
    if (!run || !el || matchMedia("(prefers-reduced-motion: reduce)").matches)
      return;
    const ctx = gsap.context(() => {
      const t = gsap.from(el.querySelectorAll(".wallTime"), {
        scaleX: 0,
        transformOrigin: "left",
        duration: 0.82,
        ease: "power3.out",
        stagger: 0.065,
        paused: true,
      });
      const observer = new IntersectionObserver(([entry]) => {
        if (entry.isIntersecting) {
          t.play();
          observer.disconnect();
        }
      });
      observer.observe(el);
      return () => observer.disconnect();
    }, el);
    return () => ctx.revert();
  }, [run]);
  if (!run) return error ? <p>Workload evidence unavailable.</p> : null;
  const lane = run.records[focus] ?? run.records[0];
  const tick = Math.ceil(run.seconds / 4),
    scale = 25 / tick;
  const name = (i: number) =>
    index ? "Batch " + run.records[i].item : "Brief " + (i + 1);
  return (
    <section className="card runtime">
      <div className="row">
        <h2>
          <Activity size={20} />
          AI generation time
        </h2>
        <div className="runOptions">
          <div className="runPicks">
            {data?.slice(0, 2).map((r, i) => (
              <button
                key={r.label}
                onClick={() => {
                  choose(i);
                  pin(0);
                }}
                aria-pressed={index === i}
              >
                {r.label}
              </button>
            ))}
          </div>
          <select
            aria-label="Recorded load test"
            value={round}
            onChange={(e) => {
              setRound(Number(e.target.value));
              pin(0);
            }}
          >
            <option value="0">Run 1</option>
            <option value="1">Run 2</option>
          </select>
        </div>
      </div>
      <div className="runtimeGrid">
        <div ref={plot} className="timeline">
          <div className="timeGuide">
            {[0, 1, 2, 3, 4].map((i) => (
              <span key={i}>{i * tick}s</span>
            ))}
          </div>
          {run.records.map((l, i) => (
            <button
              aria-pressed={focus === i}
              onMouseEnter={() => pin(i)}
              onFocus={() => pin(i)}
              onClick={() => pin(i)}
              key={index + "-" + i}
              aria-label={
                name(i) +
                ", " +
                (l.finished - l.admitted).toFixed(1) +
                " seconds"
              }
            >
              <small>{name(i)}</small>
              <div className="timeAxis">
                <div
                  className="wallTime"
                  style={{
                    width: (l.finished - l.admitted) * scale + "%",
                    left: l.admitted * scale + "%",
                  }}
                >
                  <div
                    style={{
                      width:
                        Math.max(
                          0,
                          (100 * (l.running - l.admitted)) /
                            (l.finished - l.admitted),
                        ) + "%",
                    }}
                  />
                </div>
              </div>
            </button>
          ))}
          <div className="timeKey">
            <span>Waiting</span>
            <span>Processing</span>
            <span>Recorded Docker test</span>
          </div>
        </div>
        <div className="runReadout">
          <div className="eyebrow">
            LOCAL QWEN · {run.model.split(":").pop()?.toUpperCase()}
          </div>
          <strong>
            {run.verified} / {run.n} verified
          </strong>
          <p>
            {run.seconds.toFixed(1)}s total · {run.calls} model calls
            <br />
            {run.peak} parallel inference slots
          </p>
          <div>
            <b>{name(focus)}</b> · {lane.passed ? "Passed" : "Held"}
          </div>
          <small>
            {Math.max(0, lane.running - lane.admitted).toFixed(1)}s waiting ·{" "}
            {(lane.finished - lane.running).toFixed(1)}s processing
          </small>
        </div>
      </div>
      <div className="runtimeFoot">
        <small>
          {index
            ? "Batch timings are estimated from queue polling, including storage and validation."
            : "Wall time includes queueing, writing, arithmetic checks and reading."}
        </small>
        <a
          href={hosted ? "/studio-data/runtime.json" : "/api/runtime"}
          download="timelines.json"
          onClick={(e) => {
            e.preventDefault();
            const url = URL.createObjectURL(
              new Blob([JSON.stringify(data, null, 2)], {
                type: "application/json",
              }),
            );
            const a = document.createElement("a");
            a.href = url;
            a.download = "timelines.json";
            a.click();
            setTimeout(() => URL.revokeObjectURL(url), 2000);
          }}
        >
          <ArrowDownToLine size={14} />
          Timings
        </a>
      </div>
    </section>
  );
}
