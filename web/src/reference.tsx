import { hosted } from "./api";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search, BookMarked } from "lucide-react";
import { api, type RefCard } from "./api";

type Result = {
  match?: RefCard;
  cutoff: number;
  relevance: number;
  similarity: number;
  accepted: boolean;
};
type Scope = {
  rows: {
    query: string;
    expected: number | null;
    original: boolean;
    revised: boolean;
    ids: number[];
  }[];
  stats: Record<
    "original" | "revised",
    { correct: number; held: number; hit3: number; declined: number }
  >;
};
export function ReferenceLab() {
  const [query, Q] = useState(
    "A ferry travels at fixed speed and docks for tea. Total elapsed minutes including the pause?",
  );
  const [selected, S] = useState("");
  const { data: study, error } = useQuery({
    queryKey: ["scope"],
    queryFn: () => api<Scope>("scope"),
  });
  const {
    data,
    error: failure,
    isFetching,
  } = useQuery({
    queryKey: ["reference", selected],
    queryFn: () => api<Result>("reference", { query: selected }),
    enabled: !!selected,
    staleTime: 60000,
  });
  const a = study?.stats.original,
    b = study?.stats.revised;
  return (
    <section className="lookup">
      <h2>
        <BookMarked />
        Find a method note
      </h2>
      <p>
        {hosted
          ? "Search 18 original notes by shared terms. The recorded comparison below uses the local reranker."
          : "The local index compares 18 original notes."}{" "}
        A high score suggests a topic to check. Only an exact match to a
        supported method can supply evidence for approval.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          S(query.trim());
        }}
      >
        <input
          aria-label="Reference query"
          value={query}
          onChange={(e) => Q(e.target.value)}
          minLength={8}
          maxLength={400}
          required
        />
        <button
          className="primary"
          disabled={isFetching || query.trim().length < 8}
        >
          <Search />
          {isFetching ? "Searching…" : "Look up"}
        </button>
      </form>
      {failure && <p role="alert">{failure.message}</p>}
      {data && (
        <div className="result-note" aria-live="polite">
          <small>{selected}</small>
          {data.match ? (
            <>
              <strong>
                {data.match.id} · {data.match.name}
              </strong>
              <p>{data.match.method}</p>
              <p>Common mistake · {data.match.trap}</p>
              <a target="_blank" rel="noreferrer" href={data.match.source}>
                Further reading ↗
              </a>
            </>
          ) : (
            <strong>Withheld · No sufficiently relevant method note</strong>
          )}
          <small>
            {hosted ? (
              data.relevance +
              " shared terms · Unique best match with at least two terms required"
            ) : (
              <>
                Relevance {data.relevance.toFixed(2)} · Threshold {data.cutoff}{" "}
                · Cosine similarity {data.similarity.toFixed(3)}
              </>
            )}
          </small>
        </div>
      )}
      {error && <p role="alert">{error.message}</p>}
      {study && a && b && (
        <>
          <div className="scope-pair">
            <div>
              <small>UNRELATED QUERIES WITHHELD</small>
              <b>
                {a.held} → {b.held} / 12
              </b>
            </div>
            <div>
              <small>RELEVANT NOTE IN TOP THREE</small>
              <b>
                {a.hit3} → {b.hit3} / 18
              </b>
            </div>
            <div>
              <small>RIGHT FIRST SUGGESTION</small>
              <b>
                {a.correct} → {b.correct} / 18
              </b>
            </div>
          </div>
          <p>
            On 30 new queries the reranker threshold declined {b.declined}{" "}
            answerable requests. The earlier rule used cosine similarity. Both
            policies use the same ranking. Retrieval is advisory.
          </p>
          <details>
            <summary>Inspect the 30 queries</summary>
            {study.rows.map((r, i) => (
              <div key={i} className="scope-row">
                <button
                  onClick={() => {
                    Q(r.query);
                    S(r.query);
                    document
                      .querySelector(".lookup")
                      ?.scrollIntoView({ block: "start" });
                  }}
                >
                  Try
                </button>
                <div>
                  {r.query}
                  <small>
                    {r.expected === null
                      ? "Outside scope"
                      : "Expected QA-" +
                        String(r.expected + 1).padStart(2, "0")}{" "}
                    · {r.original ? "Suggested" : "Withheld"} →{" "}
                    {r.revised
                      ? "Suggested QA-" + String(r.ids[0] + 1).padStart(2, "0")
                      : "Withheld"}
                  </small>
                </div>
              </div>
            ))}
          </details>
        </>
      )}
    </section>
  );
}
