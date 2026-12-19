import { memo, useLayoutEffect, useRef } from "react";
import { gsap } from "gsap";

export function Owl() {
  return (
    <svg viewBox="0 0 48 48" fill="none" aria-hidden="true">
      <path
        d="M5 5Q16 6 24 14Q32 6 43 5L39 17C45 29 37 40 24 44C11 40 3 29 9 17Z"
        fill="#ffc881"
      />
      <path
        d="M7 10Q18 12 24 21Q30 12 41 10L38 17Q43 30 30 32L24 39L18 32Q5 30 10 17Z"
        fill="#fdf3da"
      />
      <g className="owl-eyes">
        <circle cx="16.5" cy="23" r="6.5" fill="#322259" />
        <circle cx="31.5" cy="23" r="6.5" fill="#322259" />
        <g fill="#fff">
          <circle cx="18" cy="21" r="2.2" />
          <circle cx="33" cy="21" r="2.2" />
        </g>
      </g>
      <path d="M21 29L24 27L27 29L24 34Z" fill="#e97534" />
    </svg>
  );
}

const seq = (n: number) => Array.from({ length: n }, (_, i) => i);
const random = (n: number) => {
  const p = Math.sin(n * 12.987 + 43.625) * 3482.137;
  return p - Math.floor(p);
};
function Cypress({
  x,
  y,
  h,
  color,
}: {
  x: number;
  y: number;
  h: number;
  color: string;
}) {
  return (
    <g
      transform={"translate(" + x + " " + y + ") scale(" + h / 100 + ")"}
      fill={color}
    >
      <path d="M-1 0L-1 -9C-10 -11 -12 -36 -7 -57L-8 -56L-4 -77L-5 -75L0 -101L5 -76L4 -79L8 -52L7 -53C8 -41 16 -15 1 -9L1 0Z" />
      <path
        d="M0 -101L4 -78L3 -79L8 -49L6 -51L8 -29L5 -38L4 -30L2 -65Z"
        fill="#fff7cc"
        opacity=".22"
      />
    </g>
  );
}
function Terrace() {
  return (
    <g>
      <path
        fill="#2e255b"
        d="M661 164L752 132L900 170L893 202L870 203L863 222L659 202Z"
      />
      <path
        fill="#aa598b"
        d="M611 175L725 150L814 163L823 185L688 202L615 199Z"
      />
      <path fill="#5d3f85" d="M620 111L801 111L877 128V175H620Z" />
      <path fill="url(#portico)" d="M635 118H793V166H635Z" />
      {seq(8).map((i) => (
        <path
          key={i}
          d={`M${638 + i * 21} 117h6v51h-6z`}
          fill="#462d65"
          opacity=".62"
        />
      ))}
      <path d="M691 120H722V169H691Z" fill="#2e214f" />
      <path d="M700 130H719V167H700Z" fill="#ffbd86" />
      <path d="M700 130H709V167H700Z" fill="#7a4269" />
      {seq(8).map((i) => (
        <g
          key={i}
          transform={`translate(${799 + i * 11} ${116 + i * 2}) scale(${0.86 - i * 0.047} ${1 - i * 0.03})`}
        >
          <path d="M0 0H10L11 55H-1Z" fill="url(#stone2)" />
          <path d="M-2 0H12V3H10V6H0V3H-2ZM-1 53H11V56H-1Z" fill="#b5778b" />
        </g>
      ))}
      {seq(8).map((i) => (
        <g key={i} transform={`translate(${614 + i * 25} 109)`}>
          <path d="M0 5H12L13.5 59H-1.5Z" fill="url(#stone)" />
          <g stroke="#d78970" strokeWidth=".7">
            {seq(4).map((j) => (
              <path key={j} d={`M${1 + j * 2.3} 9L${j * 2.8} 58`} />
            ))}
          </g>
          <path d="M-3 0H15V4H13L11 8H1L-1 4H-3Z" fill="#ffe0ac" />
          <path d="M-3 3H15V4H-3ZM-2 6H14V7H-2Z" fill="#b66965" />
          <path d="M-1 56H13V58H15V61H-3V58H-1Z" fill="#ffdb9f" />
        </g>
      ))}
      <path d="M608 97L807 97L886 118V132L807 113H608Z" fill="url(#band)" />
      <path d="M806 97L886 118V132L806 113Z" fill="#754476" />
      <path d="M608 100H807V102H608ZM608 108H807V111H608Z" fill="#ffdf9a" />
      {seq(25).map((i) => (
        <path key={i} d={`M${611 + i * 8} 102h3v6h-3z`} fill="#8e5069" />
      ))}
      <path d="M712 57L797 78L888 117L803 97Z" fill="url(#roof)" />
      {seq(11).map((i) => (
        <path
          key={i}
          d={`M${709 + i * 7.9} ${58 + i * 1.75}l94 39`}
          stroke="#ffb87b"
          strokeWidth=".8"
        />
      ))}
      <path d="M602 96L707 54L812 96V100H602Z" fill="#fbd79e" />
      <path d="M620 93L707 60L795 93Z" fill="#a55062" />
      <path d="M630 92L707 63L784 92Z" fill="url(#band)" />
      <path
        d="M602 96L707 54L812 96M602 98H811"
        stroke="#fff7cc"
        strokeWidth="3"
        fill="none"
      />
      <g fill="#ffe3a5">
        <circle cx="707" cy="50" r="3" />
        <path d="M702 56L707 44L712 56Z M603 96L601 85L613 92Z M800 92L811 85L811 96Z" />
      </g>
      <circle
        cx="707"
        cy="80"
        r="9"
        stroke="#ffdc9c"
        strokeWidth="1.8"
        fill="#904960"
      />
      <path
        d="M707 71L709 78L716 80L709 82L707 89L705 82L698 80L705 78Z"
        fill="#ffdfa5"
      />
      {seq(5).map((i) => (
        <path
          key={i}
          d={`M${606 - i * 4} ${169 + i * 4}H${807 + i * 4}L${889 + i * 2} ${175 + i * 4}v4H${606 - i * 4}Z`}
          fill="url(#band)"
          stroke="#ffcc96"
          strokeWidth=".85"
        />
      ))}
    </g>
  );
}
function Cloud({
  x,
  y,
  w,
  fade,
}: {
  x: number;
  y: number;
  w: number;
  fade: number;
}) {
  return (
    <g transform={`translate(${x} ${y}) scale(${w / 300})`} opacity={fade}>
      <path
        d="M0 25Q15 18 48 19Q57 9 89 11Q117 -3 147 6Q168 -8 190 3Q219 1 227 12Q271 8 284 19L315 22Z"
        fill="url(#silk)"
      />
      <path
        d="M25 25L160 22L186 26L133 27ZM156 32L301 26L210 33Z"
        fill="#ffd292"
        opacity=".7"
      />
    </g>
  );
}
const Illustration = memo(function Illustration() {
  return (
    <svg
      className="athens"
      viewBox="0 0 1000 300"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="horizon" x1=".4" y1=".02" x2=".48" y2="1">
          <stop stopColor="#302165" />
          <stop offset=".26" stopColor="#6d48c4" />
          <stop offset=".47" stopColor="#cc73bb" />
          <stop offset=".61" stopColor="#ff9b8b" />
          <stop offset=".8" stopColor="#ffbf82" />
          <stop offset="1" stopColor="#8c71bf" />
        </linearGradient>
        <linearGradient id="stone">
          <stop stopColor="#ffeda9" />
          <stop offset=".35" stopColor="#ffcc89" />
          <stop offset=".62" stopColor="#e58069" />
          <stop offset=".71" stopColor="#b05968" />
          <stop offset="1" stopColor="#834b75" />
        </linearGradient>
        <linearGradient id="stone2">
          <stop stopColor="#e69480" />
          <stop offset=".36" stopColor="#a2577a" />
          <stop offset=".8" stopColor="#623a71" />
        </linearGradient>
        <linearGradient id="portico" x2="0" y2="1">
          <stop stopColor="#532659" />
          <stop offset="1" stopColor="#e7826d" />
        </linearGradient>
        <linearGradient id="roof" x2=".4" y2="1">
          <stop stopColor="#ffbf78" />
          <stop offset="1" stopColor="#9e4563" />
        </linearGradient>
        <linearGradient id="band" x2=".04" y2="1">
          <stop stopColor="#ffdc97" />
          <stop offset=".22" stopColor="#ed966d" />
          <stop offset="1" stopColor="#9c4a68" />
        </linearGradient>
        <linearGradient id="silk" x2="0" y2="1">
          <stop stopColor="#ffb392" />
          <stop offset="1" stopColor="#ff90c1" stopOpacity=".2" />
        </linearGradient>
        <linearGradient id="sun" x2=".1" y2="1">
          <stop stopColor="#fffbd7" />
          <stop offset=".58" stopColor="#ffdd88" />
          <stop offset="1" stopColor="#ff956e" />
        </linearGradient>
        <linearGradient id="sea" x2=".1" y2="1">
          <stop stopColor="#ffd79a" />
          <stop offset=".36" stopColor="#f9979f" />
          <stop offset=".73" stopColor="#9368cb" />
          <stop offset="1" stopColor="#6251a3" />
        </linearGradient>
        <linearGradient id="dusk" x2=".9" y2=".06">
          <stop stopColor="#1b1642" />
          <stop offset=".27" stopColor="#302064" stopOpacity=".98" />
          <stop offset=".47" stopColor="#372371" stopOpacity=".8" />
          <stop offset=".75" stopColor="#493377" stopOpacity="0" />
        </linearGradient>
        <radialGradient id="bloom">
          <stop stopColor="#fffeb7" />
          <stop offset=".44" stopColor="#ffbb58" stopOpacity=".86" />
          <stop offset="1" stopColor="#ff86af" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="mount" x2=".2" y2="1">
          <stop stopColor="#8550a8" />
          <stop offset="1" stopColor="#30235d" />
        </linearGradient>
        <linearGradient id="cliff" x2=".4" y2="1">
          <stop stopColor="#9e558d" />
          <stop offset=".5" stopColor="#513475" />
          <stop offset="1" stopColor="#261c4d" />
        </linearGradient>
      </defs>
      <rect x="-50" y="-45" width="1100" height="410" fill="url(#horizon)" />
      <g data-plane=".14">
        <g className="falling-star" opacity="0">
          <path d="M0 0L-111 34l-3 3z" fill="#fff1c6" />
          <circle cx="-114" cy="37" r="2.3" fill="white" />
        </g>
        <circle className="halo" cx="683" cy="119" r="225" fill="url(#bloom)" />
        <circle cx="683" cy="119" r="91" fill="url(#sun)" />
        <circle className="lunar" cx="701" cy="110" r="82" fill="#413877" />
        <g className="solar-dial" stroke="#fff3bd" strokeWidth="1">
          {seq(60).map((i) => (
            <path
              key={i}
              transform={`rotate(${i * 6} 683 119)`}
              d={i % 5 === 0 ? "M683 10v9" : "M683 12v4"}
            />
          ))}
        </g>
        <g stroke="#ffeedb" fill="none" strokeWidth=".65">
          {[100, 122, 125, 170, 241].map((r, i) => (
            <circle
              key={r}
              cx="683"
              cy="119"
              r={r}
              opacity={0.82 - i * 0.11}
              strokeDasharray={i === 3 ? "1 4" : ""}
            />
          ))}
          <ellipse
            cx="679"
            cy="129"
            rx="353"
            ry="100"
            transform="rotate(-16 679 129)"
            opacity=".55"
          />
          <path
            className="telescope"
            d="M390 47L518 27L556 78L471 112L390 47L437 -14"
            opacity=".32"
          />
        </g>
        {seq(135).map((i) => (
          <circle
            key={i}
            cx={random(i + 15) * 1060}
            cy={random(i + 522) * 196}
            r={random(i + 200) * 1.1 + 0.22}
            fill="#fff6cd"
            opacity={0.35 + random(i + 60) * 0.65}
          />
        ))}
        {[
          [518, 27],
          [556, 78],
          [471, 112],
          [825, 54],
          [914, 44],
          [875, 22],
          [356, 12],
          [952, 92],
          [442, 73],
        ].map(([x, y], i) => (
          <path
            key={i}
            transform={`translate(${x} ${y}) scale(${0.4 + random(23 + i)})`}
            className="starpoint"
            style={{ animationDelay: i * 0.37 + "s" }}
            d="M0 -7L1.2 -1L6 0L1.2 1L0 7L-1 1L-6 0L-1 -1Z"
            fill="#fff5c0"
          />
        ))}
      </g>
      <g data-plane=".28">
        <Cloud x={318} y={72} w={215} fade={0.58} />
        <Cloud x={439} y={124} w={211} fade={0.82} />
        <Cloud x={829} y={68} w={273} fade={0.7} />
        <Cloud x={362} y={148} w={250} fade={0.88} />
        <Cloud x={840} y={128} w={204} fade={0.8} />
        <path
          d="M180 222V146L275 110L352 143L382 137L406 146L448 145L501 172L542 146L562 151L613 165L700 208L892 151L927 162L970 119L1090 142V222Z"
          fill="#bb689e"
        />
        <path
          d="M235 215L438 137L517 183L541 174L581 183L619 166L697 199L763 200L874 182L937 172L991 140L1060 130V215Z"
          fill="url(#mount)"
        />
        <path
          d="M255 212L383 172L449 171L484 185L521 186L591 211L695 211L849 197L942 170L1060 148V218H244Z"
          fill="#69428e"
        />
        <path d="M218 211H1085V360H218Z" fill="url(#sea)" />
        {seq(83).map((i) => (
          <path
            key={i}
            d={`M${340 + random(i + 30) * 370} ${212 + random(102 + i) * 86}h${3 + random(60 + i) * 70}`}
            stroke={i % 2 ? "#fff6b8" : "#7e55a4"}
            opacity={random(i + 420) * 0.68}
            strokeWidth={1.4 * random(i + 9)}
          />
        ))}
        <path
          d="M170 150L347 151L402 194L466 202L511 222L546 225L521 228H170Z"
          fill="#423076"
        />
      </g>
      <g data-plane=".55">
        {[
          [589, 188, 56],
          [602, 188, 69],
          [577, 194, 41],
          [565, 194, 30],
          [893, 184, 80],
          [905, 193, 66],
          [923, 189, 43],
          [938, 187, 76],
          [945, 186, 52],
        ].map(([x, y, h], i) => (
          <Cypress
            key={i}
            x={x}
            y={y}
            h={h}
            color={i % 2 ? "#4c2b68" : "#67346f"}
          />
        ))}
        <Terrace />
        <path
          d="M513 279L522 256L537 248L542 226L560 211L581 211L589 187L733 187L864 192L966 174L1043 195V352H449Z"
          fill="url(#cliff)"
        />
        <path
          d="M522 255L537 247L542 226L559 211H582L590 187H611L609 200L574 217L559 230L551 248L559 250L528 264Z"
          fill="#db7d85"
        />
        <path
          d="M534 263L568 218L586 214L570 243L567 263L552 271L558 282Z"
          fill="#965691"
        />
        <path
          d="M605 204L659 190H711L661 213L671 228L615 249L622 215L594 233Z"
          fill="#60376e"
        />
        <path
          d="M726 192L823 187L820 217L850 201L849 240L889 229L914 280L842 329L738 310Z"
          fill="#35235d"
        />
        <path
          d="M706 191L812 192L790 198L723 200L730 213L760 206L765 227L689 257L679 247L706 229Z"
          fill="#945084"
        />
        {seq(27).map((i) => (
          <path
            key={i}
            d={`M${669 - i * 2.5 - i * i * 0.077} ${188 + i * 4.8}h${58 + i * 2.6}l-2 5h${-60 - i * 2.6}Z`}
            fill={i % 3 === 1 ? "#bc708c" : "#b26584"}
            stroke="#ffc28e"
            strokeWidth={1.2}
          />
        ))}
        <path
          d="M555 285L583 255L611 251L635 219L656 216L678 188H663L648 207L625 211L602 240L578 243Z"
          fill="#583367"
        />
        <path
          d="M672 334L744 273L761 245L828 238L866 212L905 185L993 170L1050 167V350Z"
          fill="#372457"
        />
        {seq(15).map((i) => (
          <Cypress
            key={i}
            x={770 + random(i + 27) * 264}
            y={221 + random(i + 4) * 54}
            h={29 + random(i + 18) * 92}
            color={i % 3 === 1 ? "#492656" : "#302056"}
          />
        ))}
      </g>
      <g data-plane="1">
        <path
          d="M-42 201L279 155L324 174L381 200L398 214L446 236L512 284L582 298L651 331H-42Z"
          fill="#281d51"
        />
        {seq(16).map((i) => (
          <Cypress
            key={i}
            x={358 + i * 10}
            y={214 + i * 5.7}
            h={32 + random(i + 2) * 83}
            color={i % 2 ? "#352058" : "#281c4e"}
          />
        ))}
        <path
          d="M513 352L713 286L751 268L801 251L825 256L846 240L885 234L942 185L1072 143V355Z"
          fill="#211946"
        />
        {[
          [810, 283, 105],
          [824, 284, 90],
          [849, 268, 116],
          [866, 273, 70],
          [956, 219, 157],
          [979, 220, 194],
          [993, 219, 103],
          [1013, 233, 175],
          [468, 303, 91],
          [501, 322, 92],
          [525, 328, 78],
          [541, 321, 59],
        ].map(([x, y, h], i) => (
          <Cypress
            key={i}
            x={x}
            y={y}
            h={h}
            color={i % 3 === 1 ? "#21163f" : "#241946"}
          />
        ))}
        {seq(80).map((i) => (
          <circle
            key={i}
            cx={693 + random(i + 1) * 380}
            cy={310 - random(i + 51) * 38 - random(i + 1) * 380 * 0.21}
            r={5 + random(i + 7) * 15}
            fill={i % 2 ? "#211840" : "#231949"}
          />
        ))}
        <path d="M628 322Q743 291 811 276T1046 203V350H650Z" fill="#191532" />
      </g>
      <path fill="url(#dusk)" d="M-100 -50H1000V360H-100Z" />
    </svg>
  );
});

export function Skyline() {
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const el = ref.current!;
    const host = el.parentElement!;
    const mm = gsap.matchMedia();
    mm.add("(prefers-reduced-motion: no-preference)", () => {
      const planes = Array.from(
        el.querySelectorAll<SVGGElement>("[data-plane]"),
      );
      const layers = planes.map((p) => ({
        x: gsap.quickTo(p, "x", { duration: 0.78, ease: "power3.out" }),
        y: gsap.quickTo(p, "y", { duration: 0.78, ease: "power3.out" }),
        depth: Number(p.dataset.plane),
      }));
      function tilt(dx: number, dy: number) {
        layers.forEach((l) => {
          l.x(-dx * 12 * l.depth);
          l.y(-dy * 6 * l.depth);
        });
      }
      function move(e: PointerEvent) {
        if (e.pointerType !== "mouse") return;
        const r = host.getBoundingClientRect();
        tilt(
          (2 * (e.clientX - r.left)) / r.width - 1,
          (2 * (e.clientY - r.top)) / r.height - 1,
        );
      }
      gsap.to(el.querySelector(".solar-dial"), {
        rotation: 360,
        duration: 96,
        transformOrigin: "50% 50%",
        repeat: -1,
        ease: "none",
      });
      gsap
        .timeline({ repeat: -1, repeatDelay: 9, delay: 1.8 })
        .set(el.querySelector(".falling-star"), { x: 570, y: 6, opacity: 0 })
        .to(el.querySelector(".falling-star"), {
          x: 432,
          y: 48,
          opacity: 1,
          duration: 0.55,
          ease: "sine.in",
        })
        .to(el.querySelector(".falling-star"), {
          x: 380,
          y: 58,
          opacity: 0,
          duration: 0.45,
          ease: "sine.out",
        });
      const rest = () => tilt(0, 0);
      host.addEventListener("pointermove", move);
      host.addEventListener("pointerleave", rest);
      gsap.from(el, {
        scale: 1.055,
        duration: 1.4,
        ease: "power3.out",
        clearProps: "transform",
      });
      return () => {
        host.removeEventListener("pointermove", move);
        host.removeEventListener("pointerleave", rest);
      };
    });
    return () => mm.revert();
  }, []);
  return (
    <div className="vista" ref={ref}>
      <Illustration />
    </div>
  );
}
