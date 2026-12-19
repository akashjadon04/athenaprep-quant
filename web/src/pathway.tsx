import { useRef, useLayoutEffect, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useQuery } from "@tanstack/react-query";
import { gsap } from "gsap";
import {
  Network,
  BookOpen,
  Sparkles,
  ScanLine,
  Fingerprint,
  ShieldCheck,
  X,
  ArrowRight,
  RotateCcw,
} from "lucide-react";
import { api, qid, type Q, type Item } from "./api";
type Evidence = Item & { mode: string };
const stations = ["Retrieve", "Write", "Read", "Prove", "Compare"];
const tools = [BookOpen, Sparkles, ScanLine, ShieldCheck, Fingerprint];
const heights = [69, 37, 69, 37, 69];

function Route({
  stage,
  select,
}: {
  stage: number;
  select: (i: number) => void;
}) {
  const map = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const ctx = gsap.context(() => {
      const path = map.current!.querySelector("path.wire") as SVGPathElement;
      const light = map.current!.querySelector("circle.light")!;
      const value = { p: 0 };
      const length = path.getTotalLength();
      const line = gsap.timeline();
      line
        .fromTo(
          path,
          { strokeDasharray: length, strokeDashoffset: length },
          { strokeDashoffset: 0, duration: 1.7, ease: "power1.inOut" },
          0,
        )
        .to(
          value,
          {
            p: length,
            duration: 1.7,
            ease: "power1.inOut",
            onUpdate() {
              const pt = path.getPointAtLength(value.p);
              light.setAttribute("cx", String(pt.x));
              light.setAttribute("cy", String(pt.y));
            },
          },
          0,
        )
        .from(
          ".milestone svg",
          {
            scale: 0.35,
            opacity: 0,
            stagger: 0.13,
            duration: 0.55,
            transformOrigin: "center",
            ease: "back.out(1.8)",
          },
          0,
        );
    }, map);
    return () => ctx.revert();
  }, []);
  return (
    <div className="routeMap" ref={map}>
      <svg viewBox="0 0 500 110" preserveAspectRatio="none" aria-hidden="true">
        <defs>
          <linearGradient id="wire-color">
            <stop stopColor="#ae93ff" />
            <stop offset=".6" stopColor="#71ebff" />
            <stop offset="1" stopColor="#ffc273" />
          </linearGradient>
        </defs>
        <path
          d="M50 69 C100 69 100 37 150 37 S200 69 250 69 S300 37 350 37 S400 69 450 69"
          stroke="#ffffff33"
          strokeDasharray="3 4"
          fill="none"
        />
        <path
          className="wire"
          d="M50 69 C100 69 100 37 150 37 S200 69 250 69 S300 37 350 37 S400 69 450 69"
          fill="none"
          stroke="url(#wire-color)"
          strokeWidth="2"
        />
        <circle className="light" cx="50" cy="69" r="3.6" fill="white" />
      </svg>
      {stations.map((name, i) => {
        const Icon = tools[i];
        return (
          <button
            className="milestone"
            key={name}
            aria-pressed={i === stage}
            onClick={() => select(i)}
            style={{
              left: i * 20 + 10 + "%",
              top: (heights[i] / 110) * 100 + "%",
            }}
          >
            <Icon />
            <span>{name}</span>
          </button>
        );
      })}
    </div>
  );
}

function Detail({ item: q, stage }: { item: Evidence; stage: number }) {
  const evidence = q.evidence;
  const nearest = q.checks.nearest;
  const notes = [
    [
      "Reference search",
      "LlamaIndex · Hugging Face · ChromaDB · FAISS",
      evidence
        ? "LlamaIndex builds the concept cards. The index combines local BGE vectors with BM25 word matches. MiniLM reranks candidates in Rerank mode."
        : "This run did not use the reference index.",
    ],
    [
      "Question author",
      "LangChain · OpenAI SDK · Ollama",
      "LangChain assembles the prompt. The OpenAI client sends it to the local model. The controlled writer chooses a setting and quantities from a checked set.",
    ],
    [
      "Independent reading",
      "Qwen · Pydantic",
      "The reader receives the student wording separately. Schema validation checks its response. A second call to the same model can still repeat a mistake.",
    ],
    [
      "Answer check",
      "Z3 · Python fractions",
      "For supported questions the solver checks the constraints and looks for a second solution. Exact arithmetic checks the displayed options. A person must still review the interpretation.",
    ],
    [
      "Nearest question",
      "Hugging Face · FAISS",
      "The closest item at validation time comes from a cosine similarity search. The duplicate check also compares the numerical structure. A high score can reflect shared exam wording.",
    ],
  ][stage];
  return (
    <div className="routeDetail" key={stage}>
      <div className="routeCaption">{notes[1]}</div>
      <h3>{notes[0]}</h3>
      <p>{notes[2]}</p>
      <div className="traceSample">
        {stage === 0 && (
          <>
            <strong>
              {q.mode} {evidence && "· " + evidence.ms + " ms"}
            </strong>
            {evidence?.cards.map((c) => (
              <a key={c.id} href={c.source} target="_blank" rel="noreferrer">
                {c.id} · {c.name} ↗
              </a>
            ))}
            {evidence?.pinned && (
              <small>The authoring method was pinned.</small>
            )}
          </>
        )}
        {stage === 1 && (
          <>
            <strong>
              {q.model} · {q.trace.writer.seconds}s
            </strong>
            {q.stem}
          </>
        )}
        {stage === 2 && (
          <>
            <strong>
              {q.model} · {q.trace.reader.seconds}s
            </strong>
            {q.observed_method} · {q.reading?.level || "Unrated"}
            <br />
            {q.reading?.support}
          </>
        )}
        {stage === 3 && (
          <>
            <strong>
              {q.checks.witnesses.length}{" "}
              {q.checks.witnesses.length === 1 ? "solution" : "solutions"} ·{" "}
              {q.checks.flags.length} flags
            </strong>
            {q.checks.flags.join(" · ") ||
              "Automated checks passed. Academic review is separate."}
            {q.checks.notes?.map((n) => (
              <span key={n}>{n}</span>
            ))}
          </>
        )}
        {stage === 4 &&
          (nearest ? (
            <>
              <strong>Similarity · {nearest.score.toFixed(3)}</strong>
              {nearest.stem}
            </>
          ) : (
            "No earlier comparison was saved."
          ))}
      </div>
    </div>
  );
}

export function Pathway({ qs, open }: { qs: Q[]; open: (id: number) => void }) {
  const [shown, show] = useState(false),
    [id, pick] = useState(0),
    [stage, select] = useState(0),
    [cycle, replay] = useState(0);
  const controlled = qs.filter((q) => q.pipeline === 2);
  const active = controlled.find((q) => q.id === id) ?? controlled[0];
  const { data, error } = useQuery({
    queryKey: ["route", active?.id, active?.revision],
    queryFn: () => api<Evidence>("items/" + active.id),
    enabled: shown && !!active,
  });
  if (!active) return null;
  return (
    <Dialog.Root open={shown} onOpenChange={show}>
      <Dialog.Trigger asChild>
        <button
          className="traceTrigger"
          aria-label="Trace a question"
          title="Trace a question"
        >
          <Network size={16} />
          <span>Trace a question</span>
        </button>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="routeShade" />
        <Dialog.Content className="routeCard">
          <div className="routeTop">
            <div className="row">
              <Dialog.Title>How it was checked</Dialog.Title>
              <Dialog.Close aria-label="Close question trace">
                <X size={18} />
              </Dialog.Close>
            </div>
            <Dialog.Description>
              Explore the recorded steps for a bank question.
            </Dialog.Description>
            <div className="routePicker">
              <select
                aria-label="Select a question to trace"
                value={active.id}
                onChange={(e) => {
                  pick(Number(e.target.value));
                  select(0);
                  replay(cycle + 1);
                }}
              >
                {controlled.map((q) => (
                  <option value={q.id} key={q.id}>
                    {qid(q.id)} · {q.skill}
                  </option>
                ))}
              </select>
              <button
                aria-label="Replay the path"
                title="Replay the path"
                onClick={() => {
                  select(0);
                  replay(cycle + 1);
                }}
              >
                <RotateCcw size={16} />
              </button>
            </div>
            <Route key={cycle} stage={stage} select={select} />
          </div>
          {data ? (
            <Detail item={data} stage={stage} />
          ) : (
            <div className="routeDetail">
              {error?.message || "Reading the saved revision…"}
            </div>
          )}
          <div className="routeFoot">
            <button
              onClick={() => {
                show(false);
                open(active.id);
              }}
            >
              Open question
            </button>
            <button className="primary" onClick={() => select((stage + 1) % 5)}>
              {stations[(stage + 1) % 5]}
              <ArrowRight size={16} />
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
