import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RunCheck, type Qualification } from "./qualification";
import { useState, useEffect } from "react";
import { Challenge } from "./challenge";
import { Sparkles } from "lucide-react";
import { createRoot } from "react-dom/client";
import {
  BookOpen,
  Check,
  ChevronRight,
  FlaskConical,
  Play,
  FileText,
  ArrowUpRight,
  ShieldCheck,
  Gauge,
} from "lucide-react";
import { Skyline, Owl } from "./landscape";
import { Journeys } from "./journeys";
import { HardRun, type HardReport } from "./hard";
import { useInteractions } from "./interactions";
import "@fontsource-variable/dm-sans";
import "@fontsource-variable/plus-jakarta-sans";
import "@fontsource/ibm-plex-mono/500.css";
import "./style.css";
import "./art.css";
import "./studio.css";
import "./motion.css";
import "./observatory.css";
import "./detail.css";
import "./showcase.css";

type Example = {
  id: string;
  stem: string;
  topic: string;
  skill: string;
  unit: string;
  difficulty: string;
  basis: string;
  options: Record<string, string>;
  solution: string[];
  feedback: Record<string, string>;
  correct: string;
};
function read<T>(file: string): Promise<T> {
  const archive = document.getElementById(file);
  if (archive)
    return Promise.resolve(JSON.parse(archive.textContent || "null") as T);
  return fetch(file).then((r) => {
    if (!r.ok) throw Error(file);
    return r.json();
  });
}
const tabs = [
  ["Solve a question", BookOpen],
  ["Check a key", FlaskConical],
  ["Hard batch", Gauge],
  ["Results", ShieldCheck],
  ["Watch demo", Play],
  ["CAT challenge", Sparkles],
] as const;
function Examples({ items }: { items: Example[] }) {
  const [idx, I] = useState(4),
    [answers, A] = useState<Record<number, string>>({});
  const q = items[idx],
    answer = answers[idx];
  return (
    <div className="library">
      <article aria-label="Solve a question">
        <div className="row">
          <small>
            {q.id} / {q.topic} / {q.difficulty}
          </small>
          <button className="text" onClick={() => I((idx + 1) % items.length)}>
            Next <ChevronRight />
          </button>
        </div>
        <h2>{q.skill}</h2>
        <p className="question">{q.stem}</p>
        <div className="optgrid">
          {Object.entries(q.options).map(([key, v]) => (
            <button
              key={key}
              onClick={() => A({ ...answers, [idx]: key })}
              aria-pressed={answer === key}
              className={
                answer && q.correct === key
                  ? "right"
                  : answer === key
                    ? "picked"
                    : ""
              }
            >
              <kbd>{key}</kbd>
              {v} {q.unit}
              {answer && q.correct === key && <Check />}
            </button>
          ))}
        </div>
        {answer ? (
          <div className="worked-answer" role="status">
            <h3>
              {answer === q.correct ? "Correct" : "The answer is " + q.correct}{" "}
              · {q.feedback[answer]}
            </h3>
            {q.solution.map((step, i) => (
              <p key={i} className={i === 1 ? "formula" : ""}>
                {step}
              </p>
            ))}
            <p>
              <b>Difficulty</b> · {q.basis}
            </p>
          </div>
        ) : (
          <p>
            Pick an option to see the reasoning and a numerical cross-check.
          </p>
        )}
      </article>
      <div className="picker">
        <h3>24 solved examples</h3>
        {["Motion", "Mixtures", "Percentages"].map((topic) => (
          <div key={topic}>
            <p>{topic}</p>
            <div>
              {items.map(
                (x, i) =>
                  x.topic === topic && (
                    <button
                      key={i}
                      aria-pressed={i === idx}
                      title={x.skill}
                      className={answers[i] ? "attempted" : ""}
                      onClick={() => I(i)}
                    >
                      {String(i + 1).padStart(2, "0")}
                    </button>
                  ),
              )}
            </div>
          </div>
        ))}
        <p>
          {Object.keys(answers).length} attempted ·{" "}
          {items.filter((q, i) => answers[i] === q.correct).length} correct
        </p>
      </div>
    </div>
  );
}
function CheckKey() {
  const [stop, S] = useState(27),
    [equal, E] = useState(true),
    [key, K] = useState(1);
  // D/56 = D/150 + D/100 + h/60. For equal driving times use 125t/(2t+h/60)=56.
  const d = 14 * stop,
    alt = (350 * stop) / 39;
  const trips = [
    { first: d / 2, second: d / 2, distance: d, label: "Equal distances" },
    {
      first: (alt * 3) / 5,
      second: (alt * 2) / 5,
      distance: alt,
      label: "Equal driving times",
    },
  ].map((x) => ({
    ...x,
    a: 75,
    b: 50,
    speed: 56,
    delay: stop,
    first: String(x.first),
    second: String(x.second),
    minutes: String((x.distance * 60) / 56),
    distance: String(x.distance),
  }));
  const options = [stop * 12, d, stop * 15, stop * 18];
  const valid =
    options[key] * 60 * 100 * 150 ===
    56 * (options[key] * 60 * 100 + options[key] * 60 * 150 + stop * 100 * 150);
  return (
    <div className="math-preview">
      <h2>Does the proposed key follow from the facts?</h2>
      <p>
        A taxi travels two legs {equal ? "of equal distance " : ""}at 75 and 50
        km/h. Including one stop of {stop} minutes, its average speed is 56
        km/h. What is the total distance?
      </p>
      <label>
        Stop duration · {stop} min
        <input
          type="range"
          value={stop}
          min={8}
          max={36}
          onChange={(e) => S(+e.target.value)}
        />
      </label>
      <div className="actions">
        {options.map((v, i) => (
          <button
            key={i}
            className={i === key ? "picked" : ""}
            aria-pressed={i === key}
            onClick={() => K(i)}
          >
            {"ABCD"[i]} · {v} km
          </button>
        ))}
        <button onClick={() => E(!equal)}>
          {equal ? "Remove equal distances" : "Assume equal distances"}
        </button>
      </div>
      {equal ? (
        <div className={valid ? "success" : "warning"} role="status">
          {valid ? "Pass · One correct key" : "Hold · Wrong key"} · The clock
          requires D/56 = D/150 + D/100 + {stop}/60. Only B gives {d} km.
        </div>
      ) : (
        <Journeys key={stop} trips={trips} restore={() => E(true)} />
      )}
      <p>
        This browser check solves one family of journeys. Change the proposed
        key or remove the distance condition to inspect a failure.
      </p>
    </div>
  );
}
const routes = ["solve", "check", "hard", "results", "demo", "challenge"];
const currentTab = () => Math.max(0, routes.indexOf(location.hash.slice(1)));

function Preview() {
  useInteractions();
  const [tab, T] = useState(currentTab),
    [items, B] = useState<Example[]>(),
    [hard, H] = useState<HardReport>(),
    [queue, Q] = useState<Qualification>(),
    [error, F] = useState(false);
  useEffect(() => {
    const sync = () => T(currentTab());
    window.addEventListener("hashchange", sync);
    return () => window.removeEventListener("hashchange", sync);
  }, []);
  useEffect(() => {
    read<Example[]>("./examples.json")
      .then(B)
      .catch(() => F(true));
    read<Qualification>("./qualification.json")
      .then(Q)
      .catch(() => F(true));
    read<HardReport>("./hard.json")
      .then(H)
      .catch(() => F(true));
  }, []);
  return (
    <div className="show">
      <div className="brandline">
        <b>
          <Owl />
          AthenaPrep
        </b>
        <div>
          {location.pathname.endsWith("/review.html") && (
            <a href="/">
              Open studio <ArrowUpRight />
            </a>
          )}
          <a href="AthenaPrep-Submission.pdf">
            <FileText /> Report
          </a>
          <a href="AthenaPrep-24-Verified.pdf">
            Solutions <ArrowUpRight />
          </a>
        </div>
      </div>
      <section className="summit">
        <Skyline />
        <div className="welcome">
          <div className="eyebrow">
            CAT Quant <span /> AI prototype
          </div>
          <h1>Question studio</h1>
          <p>Try a problem. Test the key. Follow the proof.</p>
        </div>
      </section>
      <div className="preview-tabs">
        {tabs.map(([title, Icon], i) => (
          <button
            key={title}
            aria-pressed={i === tab}
            onClick={() => {
              location.hash = routes[i];
              T(i);
            }}
          >
            <Icon />
            {title}
          </button>
        ))}
      </div>
      <section className="card block" key={tab}>
        {tab === 5 ? (
          <Challenge />
        ) : tab === 0 && items ? (
          <Examples items={items} />
        ) : tab === 1 ? (
          <CheckKey />
        ) : tab === 2 && hard ? (
          <>
            {queue && <RunCheck record={queue} />}
            <HardRun report={hard} errors={false} />
          </>
        ) : tab === 3 ? (
          <div className="score-sheet">
            <h2>What the checks caught</h2>
            <p>
              Earlier baseline · 36/36 keys on supported forms, 9/12 usable
              unfamiliar briefs. Reranking declined 2/6 unrelated queries.
              Retrieval gained one pass and lost one.
            </p>
            <h3>Controlled audit</h3>
            <p>
              All 24 new items passed with correct keys. The revised check held
              12 of 12 injected defects, up from 8. Human approval is still
              required.
            </p>
            {queue && (
              <>
                <h3>120 Hard requests · Qwen</h3>
                <p>
                  {queue.correct}/{queue.assigned} final keys matched.{" "}
                  {queue.first_clear} cleared on the first draft, {queue.clear}{" "}
                  after bounded redraws. {queue.completed - queue.clear} held.
                  Inspect the original attempts in Hard batch.
                </p>
              </>
            )}
            <h3>Six CAT-style methods</h3>
            <p>
              All 120 original problems and 360 additional sets of facts matched
              the independent calculation. The second run rejected 2,160
              deliberate edits. Try the recorded problems in CAT challenge.
              These results only cover those six methods.
            </p>
            <h3>Open generation</h3>
            <p>
              19 of 36 fresh briefs were usable. Two wrong keys escaped
              automatic flags. Only one proposed key matched in ten past-paper
              adaptations. Open drafts cannot enter a release.
            </p>
            <p>
              After inspection, corrected keys rose from 25 to 29 on the same 36
              briefs. On eight new 4B trials, five proposed keys matched.
              Replaying after repairs raised this to seven. The draft about an
              equilateral triangle is still missing.
            </p>
            <h3>Hard batch</h3>
            <p>
              The first run exhausted six commission problems. The expanded pool
              contains 3,078 distinct sets of commission facts. The second run
              is available under Hard batch.
            </p>
            <a href="AthenaPrep-24-Verified.pdf">Read the 24 solutions ↗</a>
          </div>
        ) : tab === 4 ? (
          <video
            controls
            playsInline
            preload="metadata"
            poster="Overview.png"
            src="AthenaPrep-Submission.mp4"
          />
        ) : (
          <p>
            {error
              ? "Could not open the study. Refresh to retry."
              : "Opening the study…"}
          </p>
        )}
      </section>
      <p className="show-note">
        The CAT challenge uses a server model when available. The sample sets
        contain recorded results. Run the full studio locally for Qwen
        generation, human review and release controls.
      </p>
    </div>
  );
}
const client = new QueryClient();
createRoot(document.getElementById("showcase")!).render(
  <QueryClientProvider client={client}>
    <Preview />
  </QueryClientProvider>,
);
