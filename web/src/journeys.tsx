import { useEffect, useState, memo, useLayoutEffect, useRef } from "react";
import { gsap } from "gsap";
import { Pause, Play, RotateCcw } from "lucide-react";
import "./journeys.css";

export type Journey = {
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
function numeric(x: string) {
  const [a, b] = x.split("/").map(Number);
  return a / (b || 1);
}
const fmt = (n: number) => Number(n.toFixed(2)).toLocaleString("en-IN");
const colors = ["#ffcb70", "#62ebdc"];
const routes = [
  "M65 158 C176 157 168 103 300 116 S460 153 570 117 S704 74 798 95 S922 143 1030 100",
  "M65 158 C158 163 144 205 272 192 S431 166 495 201 S642 238 719 215",
];

// A diagram of two alternatives for the same taxi. Distance and time, rather
// than the pixel lengths of these roads, determine each position.
function locationAt(t: Journey, elapsed: number) {
  const d = numeric(t.distance),
    first = numeric(t.first),
    end = numeric(t.minutes);
  const at = (first * 60) / t.a,
    departed = at + t.delay;
  const arrived = elapsed >= end - 1e-6,
    stopped = elapsed >= at && elapsed < departed;
  const position = arrived
    ? d
    : Math.min(first, (elapsed * t.a) / 60) +
      Math.max(0, ((elapsed - departed) * t.b) / 60);
  return {
    d,
    first,
    end,
    at,
    position,
    stopped,
    arrived,
    description: arrived
      ? "Arrived · " + fmt(end) + " min"
      : stopped
        ? "Stopped · " + fmt(departed - elapsed) + " min left"
        : "Travelling · " + (elapsed < at ? t.a : t.b) + " km/h",
  };
}

const Valley = memo(function Valley() {
  return (
    <g>
      <defs>
        <linearGradient id="dusk" x2="0" y2="1">
          <stop stopColor="#372b70" />
          <stop offset=".46" stopColor="#ce7493" />
          <stop offset=".82" stopColor="#ffbf85" />
          <stop offset="1" stopColor="#ffd897" />
        </linearGradient>
        <linearGradient id="water" x2="0" y2="1">
          <stop stopColor="#91699c" />
          <stop offset=".48" stopColor="#414b85" />
          <stop offset="1" stopColor="#1a2b51" />
        </linearGradient>
        <radialGradient id="glint">
          <stop stopColor="#ffe9a6" stopOpacity=".73" />
          <stop offset="1" stopColor="#ffab63" stopOpacity="0" />
        </radialGradient>
        <path
          id="cedar"
          d="M0 0V-7H-8L-3-17H-6L-1-27H-4L0-40L4-27H1L6-17H3L8-7H1V0Z"
        />
        <g id="cott">
          <path d="M0 0V-14L10-21L20-14V0Z" fill="#292443" />
          <path
            d="M-2-14L10-23L22-14"
            fill="none"
            stroke="#dd8f83"
            strokeWidth="3"
          />
          <path d="M4-10h4v5H4zM12-10h4v5h-4z" fill="#ffe3a3" />
        </g>
      </defs>
      <rect width="1100" height="132" fill="url(#dusk)" />
      <circle cx="464" cy="70" r="150" fill="url(#glint)" />
      <circle cx="464" cy="70" r="41" fill="#ffdfa2" />
      {Array.from({ length: 48 }, (_, i) => (
        <circle
          key={i}
          cx={(i * 163) % 1100}
          cy={(i * 31) % 45}
          r={i % 5 === 0 ? 1.35 : 0.65}
          fill="#fff3c4"
          opacity=".7"
        />
      ))}
      <path
        d="M0 65L105 17L173 62L227 36L286 74L338 52L440 92L507 75L533 79L638 23L678 44L703 31L808 68L902 18L1021 66L1100 30V139H0"
        fill="#835886"
      />
      <path
        d="M278 68L338 52L386 71L335 61L325 67L316 63ZM562 63L638 23L677 44L637 34L619 51L612 44ZM841 51L902 18L975 48L901 27L889 42L882 36Z"
        fill="#f4a5a0"
      />
      <path
        d="M0 15L112 64L157 54L268 88L324 83L462 115L631 67L656 74L756 31L887 72L983 43L1100 56V158H0Z"
        fill="#534376"
      />
      <path
        d="M0 88Q136 49 288 119L371 128L673 115Q825 66 1100 84V200H0"
        fill="#34345e"
      />
      <rect y="138" width="1100" height="124" fill="url(#water)" />
      {Array.from({ length: 64 }, (_, i) => (
        <rect
          key={i}
          x={i % 2 ? 310 + ((i * 71) % 250) : (i * 181) % 1100}
          y={139 + ((i * 23) % 115)}
          width={12 + ((i * 7) % 50)}
          height={1.6}
          rx="1"
          fill={i % 2 ? "#f7b794" : "#cdaed6"}
          opacity={i % 2 ? 0.47 : 0.23}
        />
      ))}
      <path
        d="M0 83Q117 110 212 95Q268 91 387 131L325 140L130 156L224 170L84 180H0ZM1100 53L1000 78L915 106L825 115L691 145L872 164L797 181L1012 190L1100 182Z"
        fill="#20284f"
      />
      {Array.from({ length: 45 }, (_, i) => (
        <use
          key={i}
          href="#cedar"
          fill="#20284f"
          transform={`translate(${i % 2 ? 920 + ((i * 83) % 190) : (i * 97) % 222} ${i % 2 ? 113 - ((i * 13) % 33) : 107 + ((i * 9) % 28)}) scale(${0.46 + ((i * 7) % 11) / 10})`}
        />
      ))}
      {Array.from({ length: 11 }, (_, i) => (
        <use
          href="#cott"
          key={i}
          transform={`translate(${779 + i * 22} ${142 + ((i * 13) % 18)}) scale(${0.7 + (i % 3) * 0.16})`}
        />
      ))}
      <path
        d="M0 158Q210 209 331 205T536 233L672 222Q796 187 910 207L1100 168V260H0"
        fill="#19213e"
      />
      {Array.from({ length: 65 }, (_, i) => (
        <use
          key={i}
          href="#cedar"
          fill="#131d38"
          transform={`translate(${(i * 97) % 1100} ${265 + ((i * 31) % 20)}) scale(${0.36 + ((i * 9) % 11) / 9 + ((i * 97) % 1100 > 800 ? 0.85 : 0)})`}
        />
      ))}
      <g fill="#151c3d">
        {[337, 369, 401, 433, 465, 497, 529, 561, 593, 625].map((x, i) => (
          <rect
            key={i}
            x={x}
            y={[125, 130, 134, 136, 136, 134, 129, 122, 112, 103][i]}
            height={159 - [125, 130, 134, 136, 136, 134, 129, 122, 112, 103][i]}
            width="7"
          />
        ))}
      </g>
    </g>
  );
});

function Route({
  index,
  state,
}: {
  index: number;
  state: ReturnType<typeof locationAt>;
}) {
  const path = useRef<SVGPathElement>(null),
    cab = useRef<SVGGElement>(null),
    point = useRef<SVGGElement>(null);
  const color = colors[index];
  useLayoutEffect(() => {
    const line = path.current!,
      length = line.getTotalLength();
    const at = (length * state.position) / state.d;
    const p = line.getPointAtLength(at),
      a = line.getPointAtLength(at - 1),
      b = line.getPointAtLength(at + 1);
    const stop = line.getPointAtLength((length * state.first) / state.d);
    point.current!.setAttribute("transform", `translate(${stop.x} ${stop.y})`);
    cab.current!.setAttribute(
      "transform",
      `translate(${p.x} ${p.y}) rotate(${(Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI})`,
    );
  }, [state]);
  return (
    <g>
      <g fill="none" strokeLinecap="round">
        <path d={routes[index]} stroke="#100f2c" strokeWidth="16" />
        <path d={routes[index]} stroke="#525473" strokeWidth="10" />
        <path
          d={routes[index]}
          stroke="#d3d6e8"
          strokeDasharray="5 9"
          strokeWidth="2"
        />
        <path
          ref={path}
          d={routes[index]}
          pathLength={1}
          strokeDasharray="1 1"
          strokeDashoffset={1 - state.position / state.d}
          stroke={color}
          strokeWidth="4"
        />
      </g>
      <g ref={point}>
        <path d="M0 -33V-3" stroke={color} strokeWidth="3" />
        <rect
          x="-14"
          y="-52"
          width="28"
          height="23"
          rx="7"
          fill={state.stopped ? color : "#161d3b"}
          stroke={color}
          strokeWidth="2"
        />
        <path
          d="M-3 -46v11M3-46v11"
          strokeWidth="3"
          stroke={state.stopped ? "#161d3b" : color}
        />
      </g>
      <g transform={index ? "translate(719 215)" : "translate(1030 100)"}>
        <path d="M0 -43 V-4" stroke="#edefff" strokeWidth="2" />
        <path d="M0 -44h27l-8 8 8 8H0Z" fill={color} />
      </g>
      <g ref={cab}>
        {!state.stopped && !state.arrived && (
          <path d="M17 -9L77 -19L80 -3L17 -5Z" fill="#fff2aa" opacity=".33" />
        )}
        <path
          d="M-22-5V-13L-14-15L-8-24H6L15-15L22-12V-5Z"
          fill={color}
          stroke="#161d3b"
          strokeWidth="2.6"
        />
        <path d="M-10-15L-6-21H-2V-15ZM1-21H5L11-15H1Z" fill="#181f43" />
        <rect x="-5" y="-28" width="10" height="4" rx="2" fill="#ffefb2" />
        <circle cx="19" cy="-10" r="2.5" fill="#ffffdd" />
        {[-13, 12].map((x) => (
          <circle
            key={x}
            cx={x}
            cy="-5"
            r="4"
            fill="#e6e7f3"
            stroke="#14152e"
            strokeWidth="3.5"
          />
        ))}
      </g>
    </g>
  );
}

export function Journeys({
  trips,
  restore,
}: {
  trips: Journey[];
  restore: () => void;
}) {
  const [ratio, R] = useState(1),
    [playing, P] = useState(false);
  const time = Math.max(...trips.map((t) => numeric(t.minutes)));
  useEffect(() => {
    if (!playing) return;
    const driver = { fraction: ratio === 1 ? 0 : ratio };
    const tween = gsap.to(driver, {
      fraction: 1,
      duration: 10 * (1 - driver.fraction),
      ease: "none",
      onUpdate: () => R(driver.fraction),
      onComplete: () => P(false),
    });
    return () => {
      tween.kill();
    };
  }, [playing]);
  const elapsed = time * ratio,
    states = trips.map((t) => locationAt(t, elapsed));
  return (
    <section className="flight atlas" aria-label="Compare two valid journeys">
      <div className="flight-head">
        <div>
          <small>HELD · TWO VALID ANSWERS</small>
          <h2>
            Same average, {fmt(Math.abs(states[0].d - states[1].d))} km apart
          </h2>
          <p>
            Both trips average {trips[0].speed} km/h, including a{" "}
            {trips[0].delay}-minute stop. The question never says which legs are
            equal.
          </p>
        </div>
        <button className="restore" onClick={restore}>
          Restore equal distances
        </button>
      </div>
      <svg
        className="valley"
        viewBox="0 0 1100 260"
        role="img"
        aria-label="The same taxi under two possible interpretations. The upper route has equal distances. The lakeside route has equal driving times."
      >
        <Valley />
        {states.map((s, i) => (
          <Route key={i} state={s} index={i} />
        ))}
      </svg>
      <div className="itinerary">
        {states.map(({ first, d, position, description, at }, i) => (
          <div key={i} className="journey">
            <div>
              <strong style={{ color: colors[i] }}>{trips[i].label}</strong>
              <span>{description}</span>
            </div>
            <div>
              <b>{fmt(position)} km</b>
              <span>
                {fmt(first)} + {fmt(d - first)} km
              </span>
            </div>
            <button
              aria-label={"Inspect stop for " + trips[i].label}
              onClick={() => {
                P(false);
                R((at + trips[i].delay / 2) / time);
              }}
            >
              <Pause size={12} />
              View stop
            </button>
          </div>
        ))}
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
