import { useState, useEffect, useLayoutEffect, useRef } from "react";
import { gsap } from "gsap";
import {
  ChevronRight,
  Route,
  Percent,
  FlaskConical,
  Sparkles,
  ShieldCheck,
  Download,
  BookOpen,
  LoaderCircle,
} from "lucide-react";
import "./challenge.css";
export type Draft = {
  topic: string;
  title: string;
  year: string;
  anchor: string;
  why: string;
  stem: string;
  options: number[];
  unit: string;
  key: number;
  seed: number;
  steps: string[];
  proof: { fits: boolean[]; relation: string };
  inference: {
    model: string;
    selected: string;
    ms: number;
    proposals: string[];
  };
};
type Study = {
  assigned: number;
  completed: number;
  verified: number;
  mutations: number;
  rows: Draft[];
};
type Profile = {
  on_demand?: boolean;
  ready: boolean;
  study: Study | null;
  methods: string[][];
};
const paper = (year: string) =>
  year === "2024"
    ? "https://online.2iim.com/CAT-question-paper-pdf/CAT%202024%20QUANT%20Slot-2.pdf"
    : "https://online.2iim.com/CAT-question-paper-pdf/CAT%202023%20QUANT%20Slot-2%20%281%29.pdf";
export function Challenge({
  local = false,
  onReview,
}: {
  local?: boolean;
  onReview?: (q: Draft) => Promise<void>;
}) {
  const [profile, setProfile] = useState<Profile>(),
    [extra, Extra] = useState<Study>(),
    [followup, Toggle] = useState(false),
    [method, M] = useState(0),
    [busy, B] = useState(false),
    [live, L] = useState<Draft>(),
    [selected, S] = useState(0),
    [answer, A] = useState(-1),
    [error, E] = useState("");
  const ref = useRef<HTMLElement>(null);
  const headers = {
    "X-Athena": "desk",
    ...(local
      ? { "X-Workspace-Key": sessionStorage.getItem("key") || "" }
      : {}),
  };
  useEffect(() => {
    const ctrl = new AbortController();
    let timer: number | undefined;
    function recorded(study: Study) {
      const methods = study.rows
        .slice(0, 6)
        .map((x) => [x.topic, x.title, x.year, x.anchor, x.why]);
      setProfile({ ready: false, study, methods });
    }
    if (!local) {
      const more = document.getElementById("./confirm.json");
      if (more) Extra(JSON.parse(more.textContent!));
      else
        void fetch("./confirm.json", { signal: ctrl.signal })
          .then((r) => r.json())
          .then((x) => {
            if (x?.completed === 360) Extra(x);
          })
          .catch(() => {});
    }
    async function get() {
      const archive = !local && document.getElementById("./challenges.json");
      if (archive) {
        recorded(JSON.parse(archive.textContent!));
        return;
      }
      try {
        const r = await fetch("/api/challenge", {
          signal: ctrl.signal,
          headers,
        });
        if (
          !r.ok ||
          !r.headers.get("content-type")?.includes("application/json")
        )
          throw Error("No generation service");
        const next: Profile = await r.json();
        if (ctrl.signal.aborted) return;
        setProfile(next);
        if (next.study && next.study.completed < next.study.assigned)
          timer = window.setTimeout(get, 6500);
      } catch {
        if (ctrl.signal.aborted) return;
        try {
          if (local) throw Error();
          const study: Study = await (
            await fetch("./challenges.json", { signal: ctrl.signal })
          ).json();
          recorded(study);
        } catch {
          if (!ctrl.signal.aborted)
            E("The challenge records are unavailable. Reload to reconnect.");
        }
      }
    }
    void get();
    return () => {
      clearTimeout(timer);
      ctrl.abort();
    };
  }, [local]);
  const methodInfo = profile?.methods[method];
  const study = followup ? extra : profile?.study;
  const examples = study?.rows.filter((d) => d.title === methodInfo?.[1]) || [];
  const q = live || examples[selected];
  useLayoutEffect(() => {
    if (!q || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const ctx = gsap.context(() => {
      gsap.from(".challenge-question,.optgrid button", {
        y: 7,
        opacity: 0.4,
        stagger: 0.04,
        duration: 0.35,
        ease: "power3.out",
        clearProps: "transform,opacity",
      });
    }, ref);
    return () => ctx.revert();
  }, [q]);
  async function write() {
    B(true);
    E("");
    try {
      const r = await fetch("/api/challenge", {
        method: "POST",
        headers: { ...headers, "Content-Type": "application/json" },
        body: JSON.stringify({ method }),
        signal: AbortSignal.timeout(75000),
      });
      if (!r.headers.get("content-type")?.includes("application/json"))
        throw Error(
          "The writer did not respond. The last verified problem is still here.",
        );
      const result = await r.json();
      if (!r.ok) throw Error(result.detail || "The server held the draft.");
      L(result);
      A(-1);
    } catch (e) {
      E(e instanceof Error ? e.message : "Unable to generate a question.");
    } finally {
      B(false);
    }
  }
  function download() {
    const a = document.createElement("a");
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(q, null, 2)], { type: "application/json" }),
    );
    a.href = url;
    a.download = "quant-challenge-" + q.seed + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  if (!profile || !methodInfo)
    return <p>{error || "Opening the challenge set…"}</p>;
  const stats = study;
  return (
    <section className="paper-challenge" ref={ref}>
      <div className="row">
        <h2>CAT challenge</h2>
        <small>
          {stats
            ? stats.verified +
              " / " +
              stats.assigned +
              " verified · " +
              stats.mutations +
              " rejected edits"
            : "Server-side inference"}
        </small>
      </div>
      <p>
        Original problems inspired by CAT Slot 2 from 2023 and 2024. Difficulty
        reflects the steps involved and awaits academic grading.
      </p>
      {extra && (
        <div className="actions" style={{ flexWrap: "wrap" }}>
          {["First 120", "Follow-up 360"].map((title, i) => (
            <button
              key={title}
              disabled={busy}
              aria-pressed={followup === !!i}
              onClick={() => {
                Toggle(!!i);
                S(0);
                A(-1);
                L(undefined);
                E("");
              }}
            >
              {title}
            </button>
          ))}
          {examples.length > 0 && (
            <select
              disabled={busy}
              aria-label="Recorded example"
              value={selected}
              onChange={(e) => {
                S(+e.target.value);
                A(-1);
                L(undefined);
                E("");
              }}
            >
              {examples.map((q, i) => (
                <option value={i} key={q.seed}>
                  Example {i + 1}
                </option>
              ))}
            </select>
          )}
        </div>
      )}
      <div className="paper-grid">
        <div className="skill-band">
          {profile.methods.map(([topic, title], i) => {
            const Icon =
              topic === "Motion"
                ? Route
                : topic === "Mixtures"
                  ? FlaskConical
                  : Percent;
            return (
              <button
                disabled={busy}
                key={i}
                aria-pressed={i === method}
                onClick={() => {
                  M(i);
                  S(0);
                  A(-1);
                  L(undefined);
                  E("");
                }}
              >
                <Icon />
                <span>{title}</span>
              </button>
            );
          })}
          <div className="paper-credit">
            <BookOpen />
            <b>CAT {methodInfo[2]} · Slot 2</b>
            <a target="_blank" rel="noreferrer" href={paper(methodInfo[2])}>
              {methodInfo[3]} ↗
            </a>
            <p>{methodInfo[4]}</p>
          </div>
        </div>
        <div className="paper-draft">
          <div className="row">
            <strong>
              {live
                ? "New draft"
                : examples.length
                  ? "Example " + (selected + 1) + " / " + examples.length
                  : methodInfo[1]}
            </strong>
            <div className="actions">
              {live && onReview && (
                <button
                  disabled={busy}
                  onClick={async () => {
                    B(true);
                    try {
                      await onReview(live);
                    } catch (e) {
                      E(String(e));
                    } finally {
                      B(false);
                    }
                  }}
                >
                  <ShieldCheck />
                  Review draft
                </button>
              )}
              {!!examples.length && (
                <button
                  disabled={busy}
                  onClick={() => {
                    A(-1);
                    L(undefined);
                    S(live ? 0 : (selected + 1) % examples.length);
                    E("");
                  }}
                >
                  {live ? "Recorded set" : "Next example"}
                  <ChevronRight />
                </button>
              )}
              {(profile.ready || profile.on_demand) && (
                <button className="primary" disabled={busy} onClick={write}>
                  {busy ? <LoaderCircle className="spin" /> : <Sparkles />}
                  {busy ? "Checking draft…" : "Generate live"}
                </button>
              )}
            </div>
          </div>
          {busy && profile.on_demand && !profile.ready && (
            <p role="status">
              Starting the server model and checking the new question. The first
              generation can take a few seconds.
            </p>
          )}
          {error && (
            <div className="warning" role="alert">
              {error}
            </div>
          )}
          {q && (
            <>
              <p className="challenge-question">{q.stem}</p>
              <div className="optgrid">
                {q.options.map((v, i) => (
                  <button
                    key={i}
                    disabled={busy}
                    aria-pressed={answer === i}
                    className={
                      answer >= 0 && q.proof.fits[i]
                        ? "right"
                        : answer === i
                          ? "picked"
                          : ""
                    }
                    onClick={() => A(i)}
                  >
                    <kbd>{"ABCD"[i]}</kbd>
                    {v.toLocaleString("en-IN")} {q.unit}
                  </button>
                ))}
              </div>
              {answer < 0 ? (
                <p>
                  Choose an answer to see the steps and test the other options.
                </p>
              ) : (
                <div className="worked-answer" role="status">
                  <h3>
                    {answer === q.key ? "Correct" : "Check your reasoning"} ·{" "}
                    {"ABCD"[q.key]} gives {q.options[q.key]} {q.unit}
                  </h3>
                  <ol>
                    {q.steps.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ol>
                  <div className="proof-pills">
                    {q.proof.fits.map((yes, i) => (
                      <span key={i} className={yes ? "pass" : ""}>
                        {"ABCD"[i]} {yes ? "fits" : "fails"}
                      </span>
                    ))}
                  </div>
                  <p>
                    <ShieldCheck size={16} />
                    {q.proof.relation}
                  </p>
                </div>
              )}
              <details>
                <summary>How this question was written</summary>
                <p>
                  SmolLM2 chose numerical brief {q.inference.selected} from four
                  possible sets of facts in {(q.inference.ms / 1000).toFixed(2)}{" "}
                  seconds. It received no answer. The program wrote the factual
                  clauses and solution, then a separate check tested the four
                  options against the printed question.
                </p>
                <p>
                  {q.inference.model} · Seed {q.seed}
                </p>
                <button onClick={download}>
                  <Download />
                  Download proof
                </button>
              </details>
            </>
          )}
          {!profile.ready && !profile.on_demand && (
            <small>
              Recorded mode · Live generation requires the server model.
            </small>
          )}
        </div>
      </div>
    </section>
  );
}
