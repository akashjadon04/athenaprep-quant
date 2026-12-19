import { useLayoutEffect, useRef } from "react";
import { gsap } from "gsap";
import { levels } from "./api";

const palettes = [
  ["#62379d", "#fa826a", "#ffe49a"],
  ["#4341ae", "#fb6e80", "#ffdc94"],
  ["#175880", "#259caa", "#a6fff8"],
  ["#573696", "#e66297", "#ffa692"],
  ["#292696", "#5375ee", "#85e7ff"],
  ["#5c2e77", "#db6447", "#ffc76d"],
  ["#086385", "#1ab9aa", "#f4fdcc"],
  ["#352782", "#9152c9", "#ffb593"],
];
export function Panorama({ index }: { index: number }) {
  const ref = useRef<SVGSVGElement>(null);
  const [blue, coral, gold] = palettes[index] || palettes[0];
  useLayoutEffect(() => {
    const mm = gsap.matchMedia();
    mm.add("(prefers-reduced-motion: no-preference)", () => {
      const ctx = gsap.context(() => {
        gsap.from(".ridge", {
          x: 26,
          duration: 0.95,
          stagger: 0.13,
          ease: "power3.out",
        });
        gsap.from(".instrument", {
          y: 34,
          opacity: 0,
          scale: 0.86,
          transformOrigin: "50% 100%",
          duration: 0.85,
          ease: "back.out(1.6)",
        });
        gsap.to(".wheel", {
          rotate: 360,
          transformOrigin: "center",
          repeat: -1,
          duration: 70,
          ease: "none",
        });
        gsap.to(".shimmer", {
          opacity: 0.3,
          stagger: 0.31,
          yoyo: true,
          repeat: -1,
          duration: 1.65,
          ease: "sine.inOut",
        });
      }, ref);
      return () => ctx.revert();
    });
    return () => mm.revert();
  }, [index]);
  return (
    <svg
      aria-hidden="true"
      className="panorama"
      ref={ref}
      viewBox="0 0 580 144"
      preserveAspectRatio="xMaxYMid slice"
    >
      <defs>
        <linearGradient id="vault" x2=".1" y2="1">
          <stop stopColor={blue} />
          <stop offset=".74" stopColor={coral} />
          <stop offset="1" stopColor={gold} />
        </linearGradient>
        <radialGradient id="dawn">
          <stop stopColor="#fff" />
          <stop offset=".35" stopColor={gold} stopOpacity=".8" />
          <stop offset="1" stopColor={gold} stopOpacity="0" />
        </radialGradient>
        <linearGradient id="brass" x2=".7" y2="1">
          <stop stopColor="#fff9d4" />
          <stop offset=".6" stopColor="#ffcb7e" />
          <stop offset="1" stopColor="#d36559" />
        </linearGradient>
        <linearGradient id="lapis" x2=".6" y2="1">
          <stop stopColor="#c1f4ff" />
          <stop offset=".32" stopColor="#9086ff" />
          <stop offset="1" stopColor="#392477" />
        </linearGradient>
      </defs>
      <path d="M0 0H580V144H0Z" fill="url(#vault)" />
      <circle cx="401" cy="86" r="147" fill="url(#dawn)" />
      <circle cx="401" cy="86" r="54" fill="#fff8c4" opacity=".85" />
      <g fill="none" stroke={gold} opacity=".75">
        {[68, 74, 99, 136, 163].map((r) => (
          <circle key={r} cx="401" cy="86" r={r} strokeWidth=".65" />
        ))}
        <circle
          className="wheel"
          cx="401"
          cy="86"
          r="91"
          strokeDasharray="1 6"
          strokeWidth="6"
        />
      </g>
      <path
        d="M112 41L180 21 212 55 273 16 312 49M513 36L538 14 559 30"
        fill="none"
        stroke="#fff7"
        strokeWidth=".8"
      />
      {[
        [112, 41],
        [180, 21],
        [212, 55],
        [273, 16],
        [312, 49],
        [513, 36],
        [538, 14],
        [559, 30],
        [243, 81],
        [365, 28],
        [432, 16],
      ].map(([x, y], i) => (
        <path
          key={i}
          className="shimmer"
          transform={`translate(${x} ${y}) scale(${i % 2 ? 0.6 : 1})`}
          d="M0 -7Q0 0 5 0Q0 0 0 7Q0 0 -5 0Q0 0 0 -7"
          fill="#ffffde"
        />
      ))}
      <path
        fill="#fff6d9"
        opacity=".53"
        d="M223 80q50-8 55-6l17-5 62 7zm237-26 51-4 41 4-19 2zm-160 1 52-3 21 4z"
      />
      <path
        className="ridge"
        fill={blue}
        opacity=".58"
        d="M30 135L92 52 130 71 171 51 211 93 263 77 310 91 332 78 383 115 485 73 523 96 561 53 603 70V160H30Z"
      />
      <path
        className="ridge"
        fill="#382563"
        opacity=".77"
        d="M50 140L118 68 170 94 220 81 289 115 345 96 417 126 464 107 507 87 538 91 590 61V156H50Z"
      />
      <g className="instrument" strokeLinejoin="round">
        <path d="M338 125l12-13h101l13 13" fill="url(#brass)" />
        <path d="M343 124h116l32 28H310Z" fill="#261751" />
        {index === 1 ? (
          <g>
            {[0, 1, 2].map((n) => (
              <g key={n} transform={`translate(0 ${-n * 18})`}>
                <path
                  d="M352 89l49-18 49 18-49 19Z"
                  fill="url(#lapis)"
                  stroke="#feedbb"
                  strokeWidth="2"
                />
                <path d="M352 89v6l49 19 49-19v-6l-49 19Z" fill="#3d285f" />
                <path d="M352 89l49 19v6l-49-19Z" fill="url(#brass)" />
              </g>
            ))}
            <path
              d="M401 9l7 24 24 7-24 7-7 22-7-22-23-7 23-7Z"
              fill="url(#brass)"
              stroke="#fffbe6"
              strokeWidth="2"
            />
          </g>
        ) : index === 2 || index === 0 ? (
          <g>
            <path d="M418 83l31 26" stroke="#29184b" strokeWidth="16" />
            <path d="M418 81l31 26" stroke="url(#brass)" strokeWidth="10" />
            <circle
              cx="391"
              cy="64"
              r="39"
              fill="url(#lapis)"
              stroke="#35265f"
              strokeWidth="10"
            />
            <circle
              cx="393"
              cy="61"
              r="39"
              fill="none"
              stroke="url(#brass)"
              strokeWidth="8"
            />
            <path
              d="M375 60l13 14 23-28"
              fill="none"
              stroke="#ffffd9"
              strokeWidth="8"
              strokeLinecap="round"
            />
          </g>
        ) : index === 3 ? (
          <g>
            <path d="M351 111V56h99v55" fill="#372459" />
            {Array.from({ length: 6 }, (_, n) => (
              <path
                key={n}
                d="M0 0h10l-1 51H1Z"
                transform={`translate(${354 + n * 16.4},55)`}
                fill="url(#brass)"
                stroke="#ffedae"
              />
            ))}
            <path
              d="M339 54l62-31 62 31v6H339ZM346 105h109v7H346Z"
              fill="url(#brass)"
            />
            <path d="M353 51l48-23 48 23Z" fill="#964379" />
            <circle cx="401" cy="42" r="6" fill={gold} />
          </g>
        ) : index === 4 ? (
          <g>
            <path
              d="M371 113l29-47 31 47m-31-47v48"
              fill="none"
              stroke="#332059"
              strokeWidth="7"
            />
            <g transform="rotate(-26 400 57)" stroke="#40275f" strokeWidth="2">
              <path
                fill="url(#brass)"
                d="M340 49h35v16h-35ZM378 43h72v28h-72Z"
              />
              <path
                fill="url(#lapis)"
                d="M354 46h50v22h-50ZM440 36h14v42h-14Z"
              />
              <ellipse cx="454" cy="57" rx="7" ry="21" fill="#c3fcfc" />
            </g>
            <circle
              cx="400"
              cy="69"
              r="9"
              fill="url(#brass)"
              stroke="#43306c"
              strokeWidth="3"
            />
          </g>
        ) : index === 5 ? (
          <g transform="rotate(-11 401 71)">
            <path
              d="M352 40h98v63h-98Z"
              fill="url(#brass)"
              stroke="#8d3e59"
              strokeWidth="3"
            />
            <path d="M352 103l49-42 49 42Z" fill="#ed9267" />
            <path
              d="M352 40l49 42 49-42Z"
              fill="#fff3cb"
              stroke="#b54e62"
              strokeWidth="2"
            />
            <circle
              cx="401"
              cy="78"
              r="14"
              fill="#a82a61"
              stroke="#ffcb75"
              strokeWidth="3"
            />
            <path
              d="M395 78l4 4 8-9"
              fill="none"
              stroke="#fff"
              strokeWidth="3"
            />
          </g>
        ) : index === 6 ? (
          <g>
            <path
              d="M370 31c0 38 25 28 25 41s-25 9-25 35h62c0-26-25-24-25-35s25-3 25-41Z"
              fill="url(#lapis)"
              stroke="#fff7ec"
              strokeWidth="3"
            />
            <path d="M379 46h44l-22 22ZM376 105l25-13 25 13Z" fill="#ffdd8d" />
            <path stroke="#fff" strokeDasharray="2 3" d="M401 67v26" />
            <path d="M364 24h74v10h-74Zm0 80h74v10h-74Z" fill="url(#brass)" />
          </g>
        ) : (
          <g>
            <path
              d="M388 27v28l-25 40q-9 16 12 16h52q20 0 12-16l-25-40V27Z"
              fill="url(#lapis)"
              stroke="#fff5cf"
              strokeWidth="3"
            />
            <path
              d="M384 70q17-7 34 0l17 28q4 9-12 9h-45q-14 0-10-9Z"
              fill="#ff846c"
            />
            <rect
              x="381"
              y="23"
              width="40"
              height="9"
              rx="4"
              fill="url(#brass)"
            />
            {[0, 1, 2].map((n) => (
              <circle
                className="shimmer"
                key={n}
                cx={392 + (n % 2) * 15}
                cy={86 - 18 * n}
                r={6 - n}
                fill="#fff5bd"
              />
            ))}
          </g>
        )}
      </g>
      <g className="ridge" fill="#201641">
        <path d="M0 86l148-11 126 45 55-4 42 9 69 4 49-13 24-13 45 1 31-34v87H0Z" />
        {[222, 254, 270, 313, 482, 505, 523, 533, 570].map((x, i) => (
          <path
            key={x}
            transform={`translate(${x},129) scale(1 ${0.42 + (i % 3) * 0.28})`}
            d="M-8 0Q-15-16 0-84Q13-13 9 0Z"
          />
        ))}
      </g>
    </svg>
  );
}

export function MixPreview({
  grid,
  fixed,
  variant,
}: {
  grid: number[];
  fixed?: { core_level: string; alternate_level: string };
  variant: number;
}) {
  const n = grid.reduce((a, b) => a + b, 0);
  const unspecified =
    fixed && variant < 0 && fixed.core_level !== fixed.alternate_level;
  const totals = levels.map((l, i) =>
    fixed
      ? unspecified
        ? 0
        : (variant === 1 ? fixed.alternate_level : fixed.core_level) === l
          ? n
          : 0
      : grid[i] + grid[3 + i] + grid[6 + i],
  );
  const ref = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const ctx = gsap.context(() => {
      gsap.from(".mix-line strong, text", {
        y: 4,
        opacity: 0.25,
        duration: 0.36,
        stagger: 0.04,
        ease: "power3.out",
        clearProps: "opacity,transform",
      });
    }, ref);
    return () => ctx.revert();
  }, [grid, variant]);

  let offset = 0;
  return (
    <section className="mix-preview card" ref={ref}>
      <div>
        <small>REQUESTED MIX</small>
        <h2>
          {n} {n === 1 ? "question" : "questions"}
        </h2>
        {unspecified ? (
          <p>
            Core · {fixed.core_level}
            <br />
            Alternate · {fixed.alternate_level}
          </p>
        ) : (
          totals.map((v, i) => (
            <div className="mix-line" key={i}>
              <i style={{ background: ["#59e7c8", "#bf9dff", "#ffb261"][i] }} />
              {levels[i]}
              <strong>{v}</strong>
            </div>
          ))
        )}
      </div>
      <svg aria-hidden="true" viewBox="-80 -80 160 160">
        <circle
          r="64"
          stroke="#ffffff52"
          strokeWidth="7"
          strokeDasharray="1 4"
          fill="none"
        />
        <circle r="51" stroke="#ffffff16" strokeWidth="14" fill="none" />
        {totals.map((v, i) => {
          const pct = (100 * v) / (n || 1),
            start = offset;
          offset += pct;
          return (
            <circle
              key={i}
              transform="rotate(-90)"
              r="51"
              fill="none"
              stroke={["#59e7c8", "#bf9dff", "#ffb261"][i]}
              strokeWidth="13"
              pathLength="100"
              strokeDasharray={`${pct} 100`}
              strokeDashoffset={-start}
            />
          );
        })}
        <text
          y="8"
          textAnchor="middle"
          fill="white"
          fontSize="26"
          fontWeight="700"
        >
          {n}
        </text>
      </svg>
    </section>
  );
}
