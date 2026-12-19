export function Emblem({ index }: { index: number }) {
  const names = ["folio", "dial", "lab"];
  const id = names[index];
  return (
    <svg className="emblem" viewBox="0 0 100 100" aria-hidden="true">
      <defs>
        <linearGradient id={id + "Gold"} x2="0.7" y2="1">
          <stop stopColor="#fff6c1" />
          <stop offset=".45" stopColor="#ffcb77" />
          <stop offset="1" stopColor="#e68952" />
        </linearGradient>
        <linearGradient id={id + "Fill"} x1="0" y1="0" x2="0.8" y2="1">
          <stop stopColor="#fff" stopOpacity=".95" />
          <stop offset="1" stopColor="#dbbeff" stopOpacity=".22" />
        </linearGradient>
      </defs>
      <circle
        cx="50"
        cy="50"
        r="42"
        stroke="currentColor"
        opacity=".16"
        fill="none"
      />
      <ellipse
        cx="50"
        cy="50"
        rx="48"
        ry="29"
        transform="rotate(-32 50 50)"
        stroke="currentColor"
        strokeWidth="1"
        opacity=".23"
        fill="none"
      />
      <ellipse cx="50" cy="84" rx="28" ry="5" fill="#160846" opacity=".24" />
      <g className="float-art">
        {index === 0 ? (
          <g transform="rotate(-9 50 52)">
            {[0, 1, 2].map((v) => (
              <g
                className={"volume book" + v}
                transform={"translate(0," + -14 * v + ")"}
                key={v}
              >
                <path
                  d="M14 62L51 50L86 61V71L48 85L14 74Q9 68 14 62"
                  fill={["#ffad69", "#9389ff", "#614db6"][v]}
                />
                <path d="M48 76L84 63V68L48 81Z" fill="#ffedc9" />
                <path d="M16 63L47 75V81L16 71Z" fill="#392678" opacity=".5" />
                <path
                  d="M14 62L50 48L86 60L47 74Z"
                  fill={["#ffcf8f", "#b1abff", "#8b79f4"][v]}
                />
                <path d="M24 65V73M37 70V78" stroke="#ffd492" strokeWidth="2" />
              </g>
            ))}
            <path d="M50 23L76 32L47 42L23 34Z" fill="none" stroke="#ffe092" />
            <path
              d="M49 26L52 31L60 32L51 34L47 39L44 34L37 33L45 30Z"
              fill="#ffe7a6"
            />
            <path d="M60 45V66L65 61L69 64V42Z" fill="#ff836e" />
          </g>
        ) : index === 1 ? (
          <g>
            <circle
              cx="50"
              cy="16"
              r="8"
              stroke="#ffcf86"
              fill="none"
              strokeWidth="4"
            />
            <rect x="44" y="20" width="12" height="12" fill="#d98649" />
            <circle cx="50" cy="56" r="32" fill="#10465a" />
            <circle cx="50" cy="53" r="32" fill={"url(#" + id + "Gold)"} />
            <circle
              cx="50"
              cy="53"
              r="26"
              fill="#163853"
              stroke="#fff8b8"
              strokeWidth="1.4"
            />
            <path
              d="M50 53V29A24 24 0 0 1 71 65Z"
              fill="#46e5cb"
              opacity=".6"
            />
            {Array.from({ length: 12 }, (_, n) => (
              <path
                key={n}
                d="M50 30V34"
                transform={"rotate(" + n * 30 + " 50 53)"}
                stroke="#fff4b0"
                strokeWidth="1.7"
              />
            ))}
            <path
              className="hands"
              d="M50 38V53L65 61"
              stroke="#ffdd97"
              fill="none"
              strokeWidth="3"
              strokeLinecap="round"
            />
            <circle cx="50" cy="53" r="4" fill="#ffad66" />
          </g>
        ) : (
          <g>
            <path
              d="M39 22V43L21 70Q17 81 29 82H71Q84 80 79 70L61 43V22Z"
              fill={"url(#" + id + "Fill)"}
              stroke="#fff4da"
              strokeWidth="2.5"
            />
            <path
              d="M34 22H66"
              stroke="#ffdfa3"
              strokeWidth="7"
              strokeLinecap="round"
            />
            <path
              d="M33 59Q42 53 52 58T68 59L77 73Q79 79 69 79H31Q22 79 24 73Z"
              fill={"url(#" + id + "Gold)"}
            />
            <path
              d="M45 29V44L37 55M30 67L27 73"
              fill="none"
              stroke="#fff"
              opacity=".8"
              strokeWidth="3.5"
              strokeLinecap="round"
            />
            <circle className="bubble" cx="57" cy="68" r="5" fill="#ff975b" />
            <circle
              className="bubble two"
              cx="43"
              cy="62"
              r="3.5"
              fill="#fff1ba"
            />
            <circle
              className="bubble three"
              cx="56"
              cy="48"
              r="3.5"
              fill="#ffead4"
            />
            <circle cx="44" cy="10" r="3.5" fill="#fff3af" />
          </g>
        )}
      </g>
      <path
        className="glint"
        d="M78 9L80 17L88 19L80 21L78 29L76 21L68 19L76 17ZM12 37L14 42L19 44L14 46L12 51L10 46L5 44L10 42Z"
        fill="#ffedac"
      />
    </svg>
  );
}
