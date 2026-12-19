import { hosted } from "./api";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "./api";
import { FlaskConical, Download, ChevronRight } from "lucide-react";
type Item = {
  stem: string;
  steps: string[];
  options: number[];
  key: number;
  answer: number;
  level: string;
  flags: string[];
  reader?: { answer: number; solution: string; reason: string };
  reason?: string;
  review_required?: boolean;
  evidence?: string;
  original?: { answer: number; steps: string[] };
  inference?: { queue_seconds: number; calls: { tokens: number }[] };
};
type Row = {
  id: number;
  type: string;
  brief: string;
  answer: number;
  note: string;
  level: string;
  valid: boolean;
  issue: string;
  result?: Item;
};
type Arm = {
  n: number;
  name: string;
  produced: number;
  prevented: number;
  usable: number;
  agreement: number;
  correct?: number;
  calls?: number;
  without_repair?: number;
  macro_f1?: number;
  matrix: number[][];
  rows: Row[];
};
type Report = { arms: Arm[] };
function Question({ q, held = false }: { q: Item; held?: boolean }) {
  return (
    <div className="entry">
      <h3>{q.stem}</h3>
      <div className="proof-pills">
        {q.options.map((o, j) => (
          <span
            key={j}
            className={
              q.key === j && !held && !q.flags.length && !q.review_required
                ? "pass"
                : ""
            }
          >
            {"ABCD"[j]} · {o}
            {q.key === j &&
              (held || q.flags.length > 0 || q.review_required) &&
              " · Proposed"}
          </span>
        ))}
      </div>
      {q.steps.map((p, j) => (
        <p key={j}>{p}</p>
      ))}
      {q.evidence && <p className="result-note">{q.evidence}</p>}
      {q.original && (
        <details>
          <summary>Original writer calculation · {q.original.answer}</summary>
          {q.original.steps.map((step, i) => (
            <p key={i}>{step}</p>
          ))}
        </details>
      )}
      {q.review_required && (
        <p className="warning">
          Unpublished draft · Check the interpretation before reuse.
        </p>
      )}
      {q.inference && (
        <p>
          {q.inference.calls.length} local model calls ·{" "}
          {q.inference.calls.reduce((a, b) => a + b.tokens, 0)} generated tokens
          · {q.inference.queue_seconds.toFixed(1)}s in queue
        </p>
      )}
      <b>Estimated {q.level}</b> · {q.reason || q.reader?.reason}
      {q.reader && (
        <p>
          Separate reader · {q.reader.answer} · {q.reader.solution}
        </p>
      )}
      {q.flags?.length > 0 && <p className="warning">{q.flags.join(" · ")}</p>}
    </div>
  );
}
export function Transfer() {
  const [selected, A] = useState<number | null>(null),
    [issues, F] = useState(false),
    [brief, B] = useState(""),
    [grounded, G] = useState(false),
    [answer, H] = useState(""),
    [explanation, X] = useState(""),
    [others, O] = useState(""),
    [pending, P] = useState(false),
    [preview, V] = useState<Item | null>(null),
    [error, E] = useState("");
  const { data: d, error: failure } = useQuery({
    queryKey: ["transfer"],
    queryFn: () => api<Report>("transfer"),
  });
  const { data: models } = useQuery({
    queryKey: ["models"],
    queryFn: () => api<{ models: string[] }>("models"),
  });
  const model =
    models?.models.find((m) => m === "athena:9b") ||
    models?.models.find((m) => m === "athena:4b");
  const arm = selected ?? (d ? d.arms.length - 1 : 0);
  const [cell, setCell] = useState<[number, number] | null>(null);
  const levels = ["Easy", "Medium", "Hard", "No draft"];
  const current = d?.arms[arm];
  async function submit() {
    P(true);
    V(null);
    E("");
    try {
      const values = others.split(",").map((s) => s.trim());
      if (
        grounded &&
        (values.length !== 3 ||
          [answer, ...values].some((s) => !/^\d+$/.test(s)) ||
          new Set([answer, ...values].map(Number)).size !== 4 ||
          explanation.trim().length < 16)
      )
        throw Error(
          "Provide a worked solution and four distinct nonnegative integers.",
        );
      V(
        await api<Item>("transfer", {
          brief,
          model,
          reference: grounded
            ? {
                key: Number(answer),
                solution: explanation,
                distractors: values.map(Number),
              }
            : null,
        }),
      );
    } catch (e) {
      E(String(e));
    } finally {
      P(false);
    }
  }
  function download() {
    const a = document.createElement("a");
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(d, null, 2)], { type: "application/json" }),
    );
    a.href = url;
    a.download = "new-methods.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <div className="transfer benchmark">
      <div className="row">
        <h2>Beyond the original 18 methods</h2>
        {d && (
          <button onClick={download}>
            <Download />
            Download results
          </button>
        )}
      </div>
      <p>
        Compare original attempts across different briefs. The latest trials
        supply no answer, solution or difficulty label to the model. Every
        missing draft counts as a miss.
      </p>
      <details className="note-box openBrief">
        <summary>
          <FlaskConical />{" "}
          {hosted
            ? "Explore local Qwen brief settings"
            : "Try a new integer-answer brief"}
        </summary>
        <p>
          {hosted
            ? "Free-form writing runs locally with Ollama. The public CAT challenge supports six live methods."
            : "Local model · " + (model || "Offline") + "."}{" "}
          Drafts stay separate from the release bank. The independent checker
          recognises exact logarithms, population variance, divisor counts,
          two-group committees and grid paths. Other wording needs a manual
          solution.
        </p>
        <div className="actions">
          <button
            disabled={pending}
            className={grounded ? "picked" : ""}
            onClick={() => {
              G(true);
              V(null);
            }}
          >
            Use a reference
          </button>
          <button
            disabled={pending}
            className={!grounded ? "picked" : ""}
            onClick={() => {
              G(false);
              V(null);
            }}
          >
            Free-form trial
          </button>
        </div>
        <fieldset disabled={pending} onChange={() => V(null)}>
          {grounded && (
            <button
              onClick={() => {
                B(
                  "A rectangular field measures 34 metres by 17 metres. Ask for the total length of fencing in metres around the boundary.",
                );
                H("102");
                X(
                  "Each pair of adjacent sides measures 34 + 17 = 51 metres. The two pairs total 102 metres.",
                );
                O("51, 68, 578");
                V(null);
              }}
            >
              Load perimeter example
            </button>
          )}
          <textarea
            aria-label="Open question brief"
            value={brief}
            onChange={(e) => B(e.target.value)}
            placeholder="Give all numerical constraints and the target. Leave out the key."
            maxLength={700}
          />
          {grounded && (
            <>
              <div className="studio-picks">
                <label>
                  Correct value
                  <input
                    inputMode="numeric"
                    value={answer}
                    onChange={(e) => H(e.target.value)}
                  />
                </label>
                <label>
                  Three spare wrong choices
                  <input
                    placeholder="14, 21, 28"
                    value={others}
                    onChange={(e) => O(e.target.value)}
                  />
                </label>
              </div>
              <textarea
                aria-label="Reference solution"
                placeholder="Explain the derivation. This reference will accompany the new question."
                maxLength={900}
                value={explanation}
                onChange={(e) => X(e.target.value)}
              />
            </>
          )}
        </fieldset>
        <button
          className="primary"
          onClick={submit}
          disabled={pending || !model || brief.trim().length < 20}
        >
          {pending ? "Writing and checking…" : "Generate experiment"}
          <ChevronRight />
        </button>
        {error && <p role="alert">{error}</p>}
        {preview && <Question q={preview} />}
      </details>
      {d && current ? (
        <>
          <div className="trial-tabs">
            {d.arms
              .map((a, j) => ({ a, j }))
              .reverse()
              .map(({ a, j }) => (
                <button
                  key={j}
                  aria-pressed={j === arm}
                  onClick={() => {
                    A(j);
                    setCell(null);
                    F(false);
                  }}
                >
                  <small>{a.name}</small>
                  <b>
                    {a.usable} / {a.n}
                  </b>{" "}
                  usable <span>{a.agreement} difficulty matches</span>
                </button>
              ))}
          </div>
          {current.calls && (
            <div className="qualityView" key={arm}>
              <section>
                <div className="eyebrow">
                  BLIND EVALUATION &nbsp; / &nbsp; QWEN 9B
                </div>
                <h3>From brief to usable draft</h3>
                {[
                  "Draft returned",
                  "Correct key",
                  "Usable",
                  "Difficulty matched",
                ].map((label, j) => {
                  const n = [
                    current.produced,
                    current.correct!,
                    current.usable,
                    current.agreement,
                  ][j];
                  return (
                    <div key={label} className="qualityBar">
                      <span>{label}</span>
                      <div>
                        <i style={{ width: (n * 100) / current.n + "%" }} />
                      </div>
                      <strong>
                        {n} / {current.n}
                      </strong>
                    </div>
                  );
                })}
                <p>
                  {current.calls} calls · {current.without_repair} usable with
                  just one writer and one reader call.
                </p>
              </section>
              <section className="routeMatrix">
                <h3>Difficulty agreement</h3>
                <p>
                  Rows show the assessment. Columns show the prediction. Choose
                  a cell to see the questions.
                </p>
                <div className="cellGrid">
                  <span />
                  {levels.map((l) => (
                    <small key={l}>{l}</small>
                  ))}
                  {current.matrix.map((row, i) => (
                    <div className="matrixRow" key={i}>
                      <small>{levels[i]}</small>
                      {row.map((n, k) => (
                        <button
                          key={k}
                          disabled={!n}
                          className={i === k ? "match" : "miss"}
                          aria-label={
                            levels[i] +
                            " assessed, " +
                            levels[k] +
                            " predicted, " +
                            n +
                            " questions"
                          }
                          aria-pressed={i === cell?.[0] && k === cell?.[1]}
                          onClick={() => {
                            setCell([i, k]);
                            F(false);
                          }}
                        >
                          {n}
                        </button>
                      ))}
                    </div>
                  ))}
                </div>
                <p>
                  Macro F1 · {current.macro_f1?.toFixed(3)} across three levels
                </p>
              </section>
            </div>
          )}
          <div className="report-note">
            <p>
              {arm === 8
                ? "This set tests calculations with examples of matching cases, revised difficulty rules for intermediate totals and a second attempt on malformed optimisation expressions. The writer and reader receive no reference answers. Some previously tested skills recur."
                : arm === 7
                  ? "Twelve additional briefs test revised arithmetic steps, difficulty rules and a guard against overlooked restrictions. Some underlying operations recur. No answers are supplied."
                  : arm === 6
                    ? "A further 24 briefs test equation solving, finite searches and revised difficulty rules. Compare the generated question, two solutions and separate assessment below."
                    : arm === 5
                      ? "The reader now names missing facts instead of returning a yes/no flag. Exact arithmetic and explicit conditions inform the estimated difficulty."
                      : arm === 4
                        ? "Development pilot. The model repeatedly flagged clear questions as insufficient. The strict score preserves those false holds. The next run changed the reader."
                        : arm === 0
                          ? "9B · Free-form baseline. Incomplete JSON, wrong keys and duplicated options count as failures."
                          : arm === 1
                            ? "4B · Revised approach on the same briefs. The writer receives a verified key. A replay cannot measure generalisation."
                            : arm === 2
                              ? "4B · First attempt on twelve further methods. Keys come from exact calculations. The author generates the question and distractors."
                              : "4B · Twelve additional briefs. A choice filter resolved " +
                                current.prevented +
                                " option collisions during construction. Two wording failures remain in this score. Practice uses an edited copy."}
            </p>
            <small>
              {current.produced} complete responses ·{" "}
              {current.n - current.produced} failed · Difficulty agreement over
              all {current.n} assignments. Assistant review only.
            </small>
          </div>
          {cell && (
            <button className="picked" onClick={() => setCell(null)}>
              Clear filter · {levels[cell[0]]} → {levels[cell[1]]} ×
            </button>
          )}
          <button
            className={issues ? "picked" : ""}
            onClick={() => {
              setCell(null);
              F(!issues);
            }}
          >
            {issues ? "Show all questions" : "Show issues only"}
          </button>
          {current.rows
            .filter((r) =>
              cell
                ? r.level === levels[cell[0]] &&
                  (r.result?.level ?? "No draft") === levels[cell[1]]
                : !issues || !r.valid || r.result?.level !== r.level,
            )
            .map((r) => (
              <details key={arm + "-" + r.id}>
                <summary>
                  {r.type} · {r.valid ? "Key confirmed" : "Held"} ·{" "}
                  {r.result?.level === r.level
                    ? r.level
                    : r.result
                      ? r.result.level + " → " + r.level
                      : "No output"}
                </summary>
                <p>{r.brief}</p>
                {r.result && <Question q={r.result} held={!r.valid} />}
                <div className="note-box">
                  <b>
                    Independent check · {r.answer} · {r.level}
                  </b>
                  <p>{r.note}</p>
                  {r.issue && <p>{r.issue}</p>}
                </div>
              </details>
            ))}
        </>
      ) : (
        <p>{failure?.message || "Loading evidence…"}</p>
      )}
    </div>
  );
}
