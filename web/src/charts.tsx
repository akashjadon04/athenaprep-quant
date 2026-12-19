import { useLayoutEffect, useRef, useState } from "react";
import { gsap } from "gsap";
import {
  ChartColumnBig,
  ChartColumnStacked,
  ChartPie,
  ChartNoAxesColumn,
} from "lucide-react";
import { type Q, levels, topics } from "./api";

const colors = ["#17bca8", "#8056f0", "#ff825e"];
const status = ["review", "held", "approved"];
const names = ["In review", "Flagged", "Approved"];
const stopped = () =>
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;

export function Counter({ n }: { n: number }) {
  const ref = useRef<HTMLElement>(null);
  const value = useRef({ n: 0 });
  useLayoutEffect(() => {
    const node = ref.current!;
    const x = value.current;
    if (stopped()) {
      x.n = n;
      node.textContent = String(n);
      return;
    }
    const t = gsap.to(x, {
      n,
      duration: 0.68,
      ease: "power3.out",
      onUpdate: () => {
        node.textContent = String(Math.round(x.n));
      },
    });
    return () => {
      t.kill();
    };
  }, [n]);
  return (
    <b ref={ref} aria-label={String(n)}>
      {n}
    </b>
  );
}

export function Charts({
  qs,
  filter,
}: {
  qs: Q[];
  filter: (name: string) => void;
}) {
  const [group, setGroup] = useState("Topic"),
    [stacked, setStacked] = useState(false),
    [visible, setVisible] = useState([true, true, true]),
    [hot, hover] = useState(-1),
    [arc, highlight] = useState(-1);
  const groups = group === "Topic" ? topics : levels;
  const rows = groups.map((g) =>
    status.map(
      (s) =>
        qs.filter(
          (q) =>
            (group === "Topic" ? q.topic : q.level) === g && q.status === s,
        ).length,
    ),
  );
  const v = rows.map((row) => row.map((n, k) => (visible[k] ? n : 0)));
  const step = Math.ceil(
    Math.max(
      4,
      ...(stacked ? v.map((row) => row.reduce((a, b) => a + b)) : v.flat()),
    ) / 4,
  );
  const ring = levels.map((l) => qs.filter((q) => q.level === l).length),
    total = qs.length;
  const bars = useRef<HTMLDivElement>(null),
    wheel = useRef<SVGSVGElement>(null);
  const barKey = JSON.stringify([v, stacked, visible, group]);
  useLayoutEffect(() => {
    const elements = bars.current!.querySelectorAll<HTMLElement>(".bar-piece");
    const shown = visible.filter(Boolean).length;
    const tween = gsap.to(elements, {
      height: (i: number) =>
        (v[Math.floor(i / 3)][i % 3] / (4 * step)) * 100 + "%",
      bottom: (i: number) =>
        stacked
          ? (v[Math.floor(i / 3)].slice(0, i % 3).reduce((x, y) => x + y, 0) /
              (4 * step)) *
              100 +
            "%"
          : "0%",
      left: (i: number) =>
        stacked
          ? "32%"
          : 50 +
            (visible.slice(0, i % 3).filter(Boolean).length - (shown - 1) / 2) *
              22 -
            9.5 +
            "%",
      width: stacked ? "36%" : "19%",
      duration: stopped() ? 0 : 0.62,
      stagger: stopped() ? 0 : 0.022,
      ease: "power3.out",
      overwrite: true,
    });
    return () => {
      tween.kill();
    };
  }, [barKey]);
  useLayoutEffect(() => {
    const arcs = wheel.current!.querySelectorAll("circle.segment");
    const t = gsap.to(arcs, {
      strokeDasharray: (i: number) =>
        Math.max(0, (ring[i] * 100) / (total || 1) - 0.85) + " 100",
      strokeDashoffset: (i: number) =>
        (-100 * ring.slice(0, i).reduce((a, b) => a + b, 0)) / (total || 1),
      duration: stopped() ? 0 : 1.05,
      stagger: stopped() ? 0 : 0.065,
      ease: "power3.out",
      overwrite: "auto",
    });
    return () => {
      t.kill();
    };
  }, [ring.join()]);
  useLayoutEffect(() => {
    const t = gsap.to(wheel.current!.querySelectorAll("circle.segment"), {
      strokeWidth: (i: number) => (arc === i ? 20 : 15),
      opacity: (i: number) => (arc < 0 || arc === i ? 1 : 0.32),
      duration: stopped() ? 0 : 0.28,
      ease: "power2.out",
      overwrite: "auto",
    });
    return () => {
      t.kill();
    };
  }, [arc]);
  const interact = (i: number) => ({
    onPointerEnter: () => highlight(i),
    onPointerLeave: () => highlight(-1),
    onFocus: () => highlight(i),
    onBlur: () => highlight(-1),
    onClick: () => filter(levels[i]),
  });
  return (
    <div className="charts liveCharts">
      <section className="card chart">
        <div className="row">
          <h2>
            <ChartNoAxesColumn />
            Review status
          </h2>
          <div className="plotTools">
            <div className="switchPlot">
              {[ChartColumnBig, ChartColumnStacked].map((Icon, k) => (
                <button
                  key={k}
                  title={k ? "Stacked bars" : "Grouped bars"}
                  aria-label={k ? "Stacked bars" : "Grouped bars"}
                  aria-pressed={stacked === !!k}
                  onClick={() => setStacked(!!k)}
                >
                  <Icon size={16} />
                </button>
              ))}
            </div>
            <select
              aria-label="Group chart"
              value={group}
              onChange={(e) => setGroup(e.target.value)}
            >
              <option>Topic</option>
              <option>Difficulty</option>
            </select>
          </div>
        </div>
        <div className="legend">
          {names.map((name, k) => (
            <button
              key={name}
              aria-pressed={visible[k]}
              aria-label={"Show " + name.toLowerCase()}
              onClick={() => {
                const next = visible.map((s, i) => (i === k ? !s : s));
                setVisible(next.some(Boolean) ? next : [true, true, true]);
              }}
            >
              <i />
              {name}
            </button>
          ))}
        </div>
        <div className="plot" ref={bars}>
          {[0, 1, 2, 3, 4].map((n) => (
            <div key={n} className="gridline" style={{ bottom: n * 25 + "%" }}>
              <span>{step * n}</span>
            </div>
          ))}
          {groups.map((name, i) => (
            <button
              className={
                "group " +
                (stacked ? "stack " : "") +
                (hot === i ? "lit" : hot < 0 ? "" : "dim")
              }
              key={i}
              onMouseEnter={() => hover(i)}
              onMouseLeave={() => hover(-1)}
              onFocus={() => hover(i)}
              onBlur={() => hover(-1)}
              aria-label={
                name +
                ", " +
                names.map((s, k) => s + " " + rows[i][k]).join(", ")
              }
              onClick={() => filter(name)}
            >
              {rows[i].map((n, k) => (
                <span key={k} className="bar-piece" aria-hidden="true">
                  <em>{!stacked && visible[k] && n > 0 ? n : ""}</em>
                </span>
              ))}
              <label>{name}</label>
              {hot === i && (
                <div className="chartTip" aria-hidden="true">
                  <b>{name}</b>
                  {names.map(
                    (s, j) =>
                      visible[j] && (
                        <div key={j}>
                          <i />
                          {s}
                          <strong>{rows[i][j]}</strong>
                        </div>
                      ),
                  )}
                </div>
              )}
            </button>
          ))}
        </div>
      </section>
      <section className="card donut">
        <h2>
          <ChartPie />
          Difficulty mix
        </h2>
        <div className="donutbody">
          <div className="mixRing">
            <svg
              viewBox="0 0 120 120"
              ref={wheel}
              aria-label="Difficulty distribution"
            >
              <circle
                cx="60"
                cy="60"
                r="48"
                stroke="#f0f2f7"
                fill="none"
                strokeWidth="15"
              />
              {ring.map((_, i) => (
                <circle
                  key={i}
                  {...interact(i)}
                  cx="60"
                  cy="60"
                  r="48"
                  fill="none"
                  pathLength="100"
                  strokeWidth="15"
                  className="segment"
                  stroke={colors[i]}
                  strokeDasharray="0 100"
                  transform="rotate(-90 60 60)"
                />
              ))}
            </svg>
            <div>
              <Counter n={arc < 0 ? total : ring[arc]} />
              {arc < 0 ? "Questions" : levels[arc]}
            </div>
          </div>
          <div className="ringKey">
            {levels.map((l, i) => (
              <button
                key={l}
                className={arc === i ? "spotlight" : ""}
                {...interact(i)}
              >
                <i style={{ background: colors[i] }} />
                {l}
                <strong>{ring[i]}</strong>
                <span>{Math.round((ring[i] * 100) / (total || 1))}%</span>
                <div className="shareTrack">
                  <div
                    style={{
                      width: (100 * ring[i]) / (total || 1) + "%",
                      background: colors[i],
                    }}
                  />
                </div>
              </button>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
