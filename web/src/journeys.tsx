import { useEffect, useState, memo } from "react";
import { gsap } from "gsap";
import { Pause, Play, RotateCcw } from "lucide-react";
type Trip = {
  distance: string;
  first: string;
  second: string;
  minutes: string;
  delay: number;
  speed: number;
  a: number;
  b: number;
  label: string;
};
export type Journey = Trip;
function numeric(x: string) {
  const [a, b] = x.split("/").map(Number);
  return a / (b || 1);
}
const fmt = (n: number) => Number(n.toFixed(2)).toLocaleString("en-IN");
export function Journeys({
  trips,
  restore,
}: {
  trips: Trip[];
  restore: () => void;
}) {
  const [ratio, R] = useState(1),
    [playing, P] = useState(false);

  const time = Math.max(...trips.map((t) => numeric(t.minutes)));
  const distance = Math.max(...trips.map((t) => numeric(t.distance)));
  useEffect(() => {
    if (!playing) return;
    const driver = { fraction: ratio === 1 ? 0 : ratio };
    const tween = gsap.to(driver, {
      fraction: 1,
      duration: 8 * (1 - driver.fraction),
      ease: "none",
      onUpdate: () => R(driver.fraction),
      onComplete: () => P(false),
    });
    return () => {
      tween.kill();
    };
  }, [playing]);
  const elapsed = time * ratio;
  const scale = (km: number) => (100 * km) / distance + "%";
  return (
    <section className="flight" aria-label="Compare two valid journeys">
      <Survey />
      <div className="flight-head">
        <div>
          <small>HELD / MISSING CONDITION</small>
          <h2>One average, two journeys</h2>
          <p>
            Both routes average {trips[0].speed} km/h including a{" "}
            {trips[0].delay}-minute stop. Which legs were equal?
          </p>
        </div>
        <button className="restore" onClick={restore}>
          Restore equal distances
        </button>
      </div>
      <div className="tracks">
        {trips.map((t, i) => {
          const d = numeric(t.distance),
            first = numeric(t.first),
            second = numeric(t.second);
          const at = (first * 60) / t.a,
            end = numeric(t.minutes);
          const position =
            Math.min(first, (elapsed * t.a) / 60) +
            Math.max(
              0,
              Math.min(second, ((elapsed - at - t.delay) * t.b) / 60),
            );
          const stopped = elapsed >= at && elapsed < at + t.delay;
          const arrived = elapsed + 0.00001 >= end;
          return (
            <div key={i} className="journey">
              <div className="track-name">
                <b>{t.label}</b>
                <span>
                  {arrived
                    ? "Arrived · " + fmt(end) + " min"
                    : stopped
                      ? "Stopped · " + fmt(at + t.delay - elapsed) + " min left"
                      : "Travelling · " + (elapsed < at ? t.a : t.b) + " km/h"}
                </span>
              </div>
              <div className="ruler">
                <div className="rail" style={{ width: scale(d) }} />
                <div className="travelled" style={{ width: scale(position) }} />
                <div className="station start" />
                <div className="station finish" style={{ left: scale(d) }} />
                <span className="leg" style={{ left: scale(first / 2) }}>
                  {t.a} km/h
                </span>
                <span
                  className="leg"
                  style={{ left: scale(first + second / 2) }}
                >
                  {t.b} km/h
                </span>
                <span className="marker" style={{ left: scale(position) }} />
                <button
                  className="halt"
                  style={{ left: scale(first) }}
                  title={"Jump to the stop at " + fmt(first) + " km"}
                  aria-label={"Inspect stop for " + t.label}
                  onClick={() => {
                    P(false);
                    R((at + t.delay / 2) / time);
                  }}
                >
                  <Pause size={10} fill="currentColor" />
                  <span>{t.delay} min stop</span>
                </button>
              </div>
              <div className="odometer">
                <b>
                  {fmt(position)} <span>/ {fmt(d)} km</span>
                </b>
                <span>
                  {fmt(first)} + {fmt(second)} km
                </span>
              </div>
            </div>
          );
        })}
        <div className="axis" aria-hidden="true">
          {[0, 1, 2, 3, 4].map((i) => (
            <span key={i} style={{ left: scale((i * distance) / 4) }}>
              {fmt((i * distance) / 4)}
              {i === 4 ? " km" : ""}
            </span>
          ))}
        </div>
      </div>
      <div className="transport">
        <button onClick={() => P(!playing)}>
          {playing ? <Pause /> : ratio === 1 ? <RotateCcw /> : <Play />}
          {playing ? "Pause" : ratio === 1 ? "Replay" : "Play"}
        </button>
        <input
          type="range"
          min={0}
          max={1000}
          aria-label="Journey clock"
          aria-valuetext={fmt(elapsed) + " minutes"}
          value={Math.round(ratio * 1000)}
          onChange={(e) => {
            P(false);
            R(+e.target.value / 1000);
          }}
        />
        <output>{fmt(elapsed)} min</output>
      </div>
    </section>
  );
}

const Survey = memo(function Survey() {
  return (
    <svg
      className="survey"
      viewBox="0 0 1100 370"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
    >
      <defs>
        <pattern
          id="graticule"
          width="32"
          height="32"
          patternUnits="userSpaceOnUse"
        >
          <path d="M0 32V0H32" fill="none" stroke="#b7eee8" opacity=".18" />
          <path d="M0 2V0H2" fill="none" stroke="#cbfffa" opacity=".4" />
        </pattern>
      </defs>
      <rect width="1100" height="370" fill="url(#graticule)" />
      <g stroke="#7aeade" fill="none">
        {Array.from({ length: 19 }, (_, i) => (
          <g opacity={i % 5 === 0 ? 0.21 : 0.1} key={i}>
            <path
              transform={`translate(${12 * i} ${-9 * i})`}
              d="M-300 130C-36 130-40 350 138 336S411 219 412 373S542 479 692 581"
            />
            <path
              transform={`translate(${-9 * i} ${8 * i})`}
              d="M540 -230C640 -70 780 -175 873 -89S862 82 1013 46S1109 162 1350 159"
            />
          </g>
        ))}
      </g>
    </svg>
  );
});
