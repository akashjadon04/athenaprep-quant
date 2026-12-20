import { hosted, sessionKey } from "./api";
import { downloadFile } from "./download";
import "./reviewer.css";
import { Runtime } from "./runtime";
import { Pathway } from "./pathway";
import { Charts, Counter } from "./charts";
import { Emblem } from "./emblems";
import { gsap } from "gsap";
import { useLayoutEffect } from "react";
import { Owl, Skyline } from "./landscape";
import { Moon, Sun, Orbit, Sparkles } from "lucide-react";
import {
  lazy,
  Suspense,
  useEffect,
  useState,
  useMemo,
  useRef,
  type ReactNode,
} from "react";
import { createRoot } from "react-dom/client";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import {
  useReactTable,
  getCoreRowModel,
  flexRender,
  type ColumnDef,
} from "@tanstack/react-table";

import {
  BookOpen,
  LayoutGrid,
  Layers3,
  ChartNoAxesCombined,
  PackageOpen,
  ScanLine,
  PanelLeft,
  Search,
  ChevronRight,
  ChevronDown,
  ArrowUpRight,
  ArrowRight,
  Plus,
  RefreshCw,
  Clock3,
  TriangleAlert,
  CheckCircle2,
  LibraryBig,
  Box,
  Play,
  Download,
  LogOut,
} from "lucide-react";
import {
  api,
  request,
  topics,
  levels,
  states,
  qid,
  stamp,
  type Q,
  type Desk,
  type Run,
} from "./api";
const RunCheck = lazy(async () => ({
  default: (await import("./qualification")).RunCheck,
}));
const Review = lazy(async () => ({
  default: (await import("./panels")).Review,
}));
const Lab = lazy(async () => ({ default: (await import("./panels")).Lab }));
import "@fontsource-variable/dm-sans";
import "@fontsource-variable/plus-jakarta-sans";
import "@fontsource/ibm-plex-mono/500.css";
import "katex/dist/katex.min.css";
import "./style.css";
import "./art.css";
import "./studio.css";
import "./paper-builder.css";
import "./motion.css";
import "./observatory.css";
import "./detail.css";
import { useInteractions } from "./interactions";
import { Panorama, MixPreview } from "./observatory";
import {
  Route,
  FlaskRound,
  Percent,
  ShieldCheck,
  FileCheck2,
  ClipboardList,
} from "lucide-react";
import { Timer, FlaskConical } from "lucide-react";
const Challenge = lazy(async () => ({
  default: (await import("./challenge")).Challenge,
}));
const Practice = lazy(async () => ({
  default: (await import("./workspaces")).Practice,
}));
const Bench = lazy(async () => ({
  default: (await import("./workspaces")).Bench,
}));

const client = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: true } },
});
const pages = [
  "Overview",
  "Generation studio",
  "Review desk",
  "Question bank",
  "Evaluation lab",
  "Releases",
  "Practice room",
  "Validation bench",
];
const icons = [
  LayoutGrid,
  Layers3,
  ScanLine,
  LibraryBig,
  ChartNoAxesCombined,
  Box,
  Timer,
  FlaskConical,
];
type Nav = (p: number, filter?: string) => void;
const active = (r: Run) =>
  r.slots.some((s) => ["queued", "running"].includes(s.status));
const paths = [
  "overview",
  "challenge",
  "review",
  "bank",
  "evaluation",
  "releases",
  "practice",
  "check",
];
function route() {
  return hosted ? Math.max(0, paths.indexOf(location.hash.slice(1))) : 0;
}
function App() {
  useInteractions();
  const [night, setNight] = useState(
    () => localStorage.getItem("athena-theme") === "night",
  );
  useLayoutEffect(() => {
    document.documentElement.classList.toggle("night", night);
    localStorage.setItem("athena-theme", night ? "night" : "sunset");
  }, [night]);
  const [page, setPage] = useState(route),
    [current, setCurrent] = useState(0),
    [filter, setFilter] = useState("All"),
    [search, setSearch] = useState(""),
    [side, setSide] = useState(false),
    [notice, setNotice] = useState("");
  const [userMenu, setUserMenu] = useState(false);
  const find = useRef<HTMLInputElement>(null);
  const { data, error, refetch } = useQuery({
    queryKey: ["desk"],
    queryFn: () => api<Desk>("desk"),
    refetchInterval: (q) => (q.state.data?.runs.some(active) ? 2000 : 30000),
  });
  const { data: models } = useQuery({
    queryKey: ["models"],
    queryFn: () => api<{ models: string[]; default: string }>("models"),
    refetchInterval: 20000,
    enabled: !!data,
  });
  useLayoutEffect(() => {
    if (!data || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const ctx = gsap.context(() => {
      const layers = document.querySelectorAll(
        "main .matrix input, main .dispatch > div, main .mark-rules > div, main .facets button, main tbody tr:nth-child(-n+6) .summary",
      );
      if (layers.length)
        gsap.from(layers, {
          opacity: 0.4,
          y: 5,
          duration: 0.32,
          stagger: 0.035,
          delay: 0.08,
          ease: "power2.out",
          clearProps: "opacity,transform",
        });
      gsap.fromTo(
        "main",
        { opacity: 0.7, y: 7 },
        {
          opacity: 1,
          y: 0,
          duration: 0.32,
          ease: "power2.out",
          clearProps: "opacity,transform",
        },
      );
    });
    return () => ctx.revert();
  }, [page, current, !!data]);
  useEffect(() => {
    if (!hosted) return;
    function navigate() {
      if (["#demo", "#results", "#solve", "#hard"].includes(location.hash)) {
        location.replace("/review.html" + location.hash);
        return;
      }
      setPage(route());
      setCurrent(0);
      setSearch("");
      setFilter("All");
      setSide(false);
      window.scrollTo(0, 0);
    }
    navigate();
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);
  const go: Nav = (p, f = "All") => {
    if (hosted && location.hash !== "#" + paths[p])
      history.pushState(null, "", "#" + paths[p]);
    setSearch("");
    setFilter(f);
    setPage(p);
    setCurrent(0);
    setSide(false);
    window.scrollTo(0, 0);
  };
  const open = (id: number) => {
    setCurrent(id);
    setSide(false);
    window.scrollTo(0, 0);
  };
  useEffect(() => {
    function keys(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        find.current?.focus();
      }
      if (e.key === "Escape") {
        setUserMenu(false);
        setSide(false);
      }
    }
    window.addEventListener("keydown", keys);
    return () => window.removeEventListener("keydown", keys);
  }, []);
  useEffect(() => {
    if (!notice) return;
    const id = setTimeout(() => setNotice(""), 4500);
    return () => clearTimeout(id);
  }, [notice]);
  const notify = (s: string) => {
    setNotice(s);
    client.invalidateQueries();
  };
  if (!data)
    return (
      <div className="empty fullscreen">
        <BookOpen size={38} />
        <h2>AthenaPrep</h2>
        {error?.message === "Login required" ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sessionStorage.setItem(
                "key",
                String(new FormData(e.currentTarget).get("key")),
              );
              refetch();
            }}
          >
            <input
              type="password"
              name="key"
              placeholder="Workspace key"
              required
            />
            <button className="primary">Open workspace</button>
          </form>
        ) : error ? (
          <button onClick={() => refetch()}>Reconnect</button>
        ) : (
          "Opening workspace…"
        )}
      </div>
    );
  const qs = data.questions;
  const queue = qs.filter((q) => ["review", "held"].includes(q.status));
  const selected = qs.find((q) => q.id === current);
  return (
    <div className={"shell " + (side ? "toggle" : "")}>
      <aside>
        <button className="brand" onClick={() => go(0)}>
          <span className="logo">
            <Owl />
          </span>
          AthenaPrep
        </button>
        <div className="nav">
          {pages.map((p, i) => {
            const Icon = icons[i];
            return (
              <div key={p}>
                {(i === 0 || i === 4) && (
                  <div className="caption">
                    {i === 0 ? "Workspace" : "Insights & delivery"}
                  </div>
                )}
                <button
                  aria-current={page === i ? "page" : undefined}
                  className={page === i ? "selected" : ""}
                  onClick={() => go(i)}
                >
                  <Icon size={18} />
                  {p}
                  {i === 2 && !!queue.length && <b>{queue.length}</b>}
                </button>
              </div>
            );
          })}
        </div>
        <div className="foot">
          <div className="engine">
            <span
              className={hosted || models?.models.length ? "dot" : "dot off"}
            />
            <span>
              {hosted
                ? "Server AI · SmolLM2"
                : models?.models.length
                  ? "Local inference"
                  : "Inference offline"}
            </span>
            <small>
              {hosted
                ? "Six live methods"
                : models?.models.length
                  ? models.models.length +
                    " model" +
                    (models.models.length > 1 ? "s" : "") +
                    " available"
                  : "Check Ollama"}
            </small>
          </div>
          <button className="profile" onClick={() => setUserMenu(!userMenu)}>
            <span className="avatar">AP</span>
            <span>
              Academic desk<small>{data.user}</small>
            </span>
            <ChevronDown size={16} />
          </button>
          {userMenu && (
            <div className="account">
              <p>
                {hosted ? "This tab only" : "Local workspace"} · {data.user}
              </p>
              <button
                onClick={() => {
                  if (hosted) {
                    if (
                      !window.confirm(
                        "Reset this tab? Saved drafts, decisions and releases will be cleared.",
                      )
                    )
                      return;
                    sessionStorage.removeItem(sessionKey);
                    sessionStorage.removeItem("athena-rehearsal-v2");
                  } else sessionStorage.clear();
                  location.reload();
                }}
              >
                <LogOut size={15} />
                Reset session
              </button>
            </div>
          )}
        </div>
      </aside>
      {side && (
        <button
          className="scrim"
          aria-label="Close menu"
          onClick={() => setSide(false)}
        />
      )}
      <div className="workspace">
        <header>
          <button
            className="icon"
            aria-label="Toggle sidebar"
            onClick={() => setSide(!side)}
          >
            <PanelLeft size={18} />
          </button>
          <span className="divider" />
          <span className="crumb">CAT Quant</span>
          <ChevronRight className="crumb" size={14} />
          <strong>{selected ? "Question review" : pages[page]}</strong>
          <Pathway qs={qs} open={open} />
          <label className="search">
            <Search size={17} />
            <input
              ref={find}
              placeholder="Search questions…"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setCurrent(0);
                if (hosted) history.replaceState(null, "", "#bank");
                setPage(3);
                setFilter("All");
              }}
            />
            <kbd>⌘ K</kbd>
          </label>
          <button
            className="icon theme"
            title={night ? "Sunset theme" : "Night theme"}
            aria-label={night ? "Sunset theme" : "Night theme"}
            onClick={() => setNight(!night)}
          >
            {night ? <Sun /> : <Moon />}
          </button>
          <button
            className="icon"
            title="Refresh workspace"
            onClick={() =>
              refetch().then((r) =>
                setNotice(r.error ? "Connection lost" : "Workspace refreshed"),
              )
            }
          >
            <RefreshCw size={17} />
          </button>
        </header>
        <main>
          {hosted && (
            <nav className="reviewer-strip" aria-label="Submission materials">
              <span>
                <Sparkles size={14} /> Prototype <i>·</i> Changes stay in this
                tab
              </span>
              <a href="/review.html#solve">
                <BookOpen size={15} />
                24 examples
              </a>
              <a href="/review.html#demo">
                <Play size={14} />
                Demo
              </a>
              <a
                href="/AthenaPrep-Submission.pdf"
                target="_blank"
                rel="noreferrer"
              >
                <FileCheck2 size={15} />
                Report
              </a>
              <a
                href="https://github.com/akashjadon04/athenaprep-quant"
                target="_blank"
                rel="noreferrer"
              >
                Source <ArrowUpRight size={14} />
              </a>
            </nav>
          )}
          {error && (
            <div className="warning">
              Connection lost · Showing last successful refresh
            </div>
          )}
          <Suspense fallback={<div className="empty">Loading workspace…</div>}>
            {selected ? (
              <Review
                key={current}
                id={current}
                reviewer={data.user === "reviewer"}
                notify={notify}
                back={() => setCurrent(0)}
                next={() => {
                  const next =
                    queue[
                      (queue.findIndex((q) => q.id === current) + 1) %
                        queue.length
                    ];
                  if (next && next.id !== current) open(next.id);
                  else go(2);
                }}
              />
            ) : page === 0 ? (
              <Overview qs={qs} go={go} open={open} />
            ) : page === 1 ? (
              <Studio
                runs={data.runs}
                models={models}
                notify={notify}
                go={go}
              />
            ) : page === 4 ? (
              <Lab key={filter} hard={filter === "hard"} />
            ) : page === 6 ? (
              <Practice />
            ) : page === 7 ? (
              <Bench />
            ) : page === 5 ? (
              <Releases data={data} notify={notify} go={go} />
            ) : (
              <>
                <Title
                  title={pages[page]}
                  description={
                    page === 2
                      ? "Resolve validation flags and record academic decisions."
                      : "Explore every draft and its revision history."
                  }
                >
                  <button className="primary" onClick={() => go(1)}>
                    <Plus />
                    {hosted ? "Generate live" : "New batch"}
                  </button>
                </Title>
                <Table
                  key={page + filter}
                  review={page === 2}
                  rows={page === 2 ? queue : qs}
                  initial={filter}
                  search={search}
                  open={open}
                />
              </>
            )}
          </Suspense>
        </main>
        <nav className="mobile-links" aria-label="Main navigation">
          {[0, 1, 3, 4, 6].map((n, i) => {
            const Icon = icons[n];
            return (
              <button
                key={n}
                aria-current={n === page ? "page" : undefined}
                onClick={() => go(n)}
              >
                <Icon />
                <small>
                  {["Home", "Create", "Bank", "Evidence", "Practice"][i]}
                </small>
              </button>
            );
          })}
        </nav>
      </div>
      {notice && (
        <div className="toast" role="status">
          {notice}
        </div>
      )}
    </div>
  );
}
export function Title({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children?: ReactNode;
}) {
  const HeadIcon = title.startsWith("QA-")
    ? ScanLine
    : icons[pages.indexOf(title)] || Orbit;
  return (
    <div className="title chapter" data-chapter={pages.indexOf(title)}>
      <Panorama index={Math.max(0, pages.indexOf(title))} />
      <div className="insignia" aria-hidden="true">
        <HeadIcon />
      </div>
      <div className="heading-info">
        <small>
          {[
            "",
            "01   /   AUTHOR",
            "02   /   VERIFY",
            "03   /   ARCHIVE",
            "04   /   MEASURE",
            "05   /   DELIVER",
            "06   /   PRACTISE",
            "07   /   EXPERIMENT",
          ][pages.indexOf(title)] || "EDITORIAL REVIEW"}
        </small>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      <div className="actions">{children}</div>
    </div>
  );
}

function Overview({
  qs,
  go,
  open,
}: {
  qs: Q[];
  go: Nav;
  open: (id: number) => void;
}) {
  const { data: pool } = useQuery({
    queryKey: ["pool-v2"],
    queryFn: () => api<unknown[]>("practice"),
    staleTime: 60000,
  });
  const { data: report } = useQuery({
    queryKey: ["benchmark"],
    queryFn: () =>
      api<{ usable: number; n: number; caught: number; defects: number }>(
        "benchmark",
      ),
    staleTime: 60000,
  });
  const count = (state: string) =>
    qs.filter((q) => q.status === state || state === "All").length;
  const stats = ["All", "review", "held", "approved"],
    labels = ["Bank questions", "In review", "Flagged", "Approved"];
  const symbols = [LibraryBig, Clock3, TriangleAlert, CheckCircle2];
  const all = qs.length;
  const overview = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const ctx = gsap.context(() => {
      gsap.from(".float-art", {
        scale: 0.78,
        y: 8,
        duration: 0.9,
        stagger: 0.1,
        ease: "back.out(1.6)",
        transformOrigin: "center",
      });
      gsap.from(".stat", {
        y: 12,
        opacity: 0,
        duration: 0.42,
        ease: "power2.out",
        stagger: 0.05,
        clearProps: "opacity,transform",
      });
      gsap.from(".meter .filled", {
        opacity: 0,
        scaleY: 0.1,
        duration: 0.25,
        stagger: 0.012,
        clearProps: "opacity,transform",
      });
    }, overview);
    return () => ctx.revert();
  }, []);
  return (
    <div ref={overview}>
      <section className="summit">
        <Skyline />
        <div className="welcome">
          <div className="eyebrow">
            <Sparkles /> CAT Quant <span />{" "}
            {hosted ? "AI engineering prototype" : "Editorial workspace"}
          </div>
          <h1>Question studio</h1>
          <p>
            {all
              ? `${count("review")} ready for review · ${count("held")} flagged for a closer look`
              : "Start a batch to build your first question set."}
          </p>
          <div className="actions">
            <button className="start" onClick={() => go(1)}>
              <Plus />
              {hosted ? "Generate live" : "New batch"}
            </button>
            <button className="glass" onClick={() => go(2)}>
              <ScanLine />
              Review queue
            </button>
          </div>
        </div>
      </section>
      <Suspense fallback={null}>
        <RunCheck />
      </Suspense>
      <section className="shortcuts card" aria-label="Test the question bank">
        <button onClick={() => go(4)}>
          <Emblem index={0} />
          <div>
            <b>Inspect the evidence</b>
            <small>
              {report
                ? report.usable +
                  "/" +
                  report.n +
                  " supported keys · " +
                  report.caught +
                  " faults caught"
                : "Evaluation lab"}
            </small>
          </div>
          <ArrowUpRight />
        </button>
        <button onClick={() => go(6)}>
          <Emblem index={1} />
          <div>
            <b>Try a timed set</b>
            <small>
              {pool?.length || "Timed"} questions · Worked solutions
            </small>
          </div>
          <ArrowUpRight />
        </button>
        <button onClick={() => go(7)}>
          <Emblem index={2} />
          <div>
            <b>Challenge the validator</b>
            <small>See why one missing fact matters</small>
          </div>
          <ArrowUpRight />
        </button>
      </section>
      <div className="stats">
        {stats.map((s, i) => {
          const Icon = symbols[i];
          return (
            <button
              className={"stat card stat" + i}
              key={s}
              onClick={() => go(3, s)}
            >
              <span className="statIcon">
                <Icon size={20} />
              </span>
              <span>
                {labels[i]}
                <Counter n={count(s)} />
              </span>
              <ArrowUpRight size={16} />
              <span className="meter" aria-hidden="true">
                {Array.from({ length: 30 }, (_, k) => (
                  <i
                    key={k}
                    style={{ "--i": k } as React.CSSProperties}
                    className={
                      k < Math.round((30 * count(s)) / (all || 1))
                        ? "filled"
                        : ""
                    }
                  />
                ))}
              </span>
            </button>
          );
        })}
      </div>
      <Charts qs={qs} filter={(name) => go(3, name)} />
      <Runtime />
      <Table rows={qs.slice(0, 6)} open={open} full={() => go(3)} />
    </div>
  );
}

export function Badge({ s }: { s: string }) {
  return (
    <span className={"badge " + s}>
      <i />
      {states[s] || s}
    </span>
  );
}
function Table({
  rows,
  initial = "All",
  search = "",
  open,
  full,
  review = false,
}: {
  review?: boolean;
  rows: Q[];
  initial?: string;
  search?: string;
  open: (id: number) => void;
  full?: () => void;
}) {
  const [topic, setTopic] = useState(
      topics.includes(initial) ? initial : "All",
    ),
    [level, setLevel] = useState(levels.includes(initial) ? initial : "All"),
    [state, setState] = useState(initial in states ? initial : "All"),
    [origin, setOrigin] = useState("All");
  const filtered = useMemo(
    () =>
      rows.filter(
        (q) =>
          (topic === "All" || topic === q.topic) &&
          (level === "All" || level === q.level) &&
          (state === "All" || state === q.status) &&
          (origin === "All" || q.pipeline === Number(origin)) &&
          [q.stem, qid(q.id), q.skill, q.topic]
            .join(" ")
            .toLowerCase()
            .includes(search.toLowerCase()),
      ),
    [rows, topic, level, state, search, origin],
  );
  const cols = useMemo<ColumnDef<Q>[]>(
    () => [
      {
        header: "Question",
        cell: (r) => (
          <div className="summary">
            {review && r.row.original.checks.flags[0] && (
              <em>{r.row.original.checks.flags[0]}</em>
            )}
            <strong>{r.row.original.skill}</strong>
            <small>{r.row.original.stem}</small>
          </div>
        ),
      },
      { header: "Topic", accessorKey: "topic" },
      {
        header: "Difficulty",
        cell: (r) => (
          <div className="level">
            <span>
              {levels.map((l, i) => (
                <i
                  key={l}
                  className={
                    i <= levels.indexOf(r.row.original.level) ? "fill" : ""
                  }
                />
              ))}
            </span>
            {r.row.original.level}
          </div>
        ),
      },
      { header: "Status", cell: (r) => <Badge s={r.row.original.status} /> },
      { header: "ID", cell: (r) => <code>{qid(r.row.original.id)}</code> },
      { id: "view", cell: () => <ChevronRight size={16} /> },
    ],
    [review],
  );
  const table = useReactTable({
    data: filtered,
    autoResetPageIndex: false,
    columns: cols,
    getCoreRowModel: getCoreRowModel(),
  });
  return (
    <>
      <section className="card table">
        {!full && (
          <div className="facets">
            {(review ? ["review", "held"] : topics).map((label, i) => {
              const subset = rows.filter(
                (q) => (review ? q.status : q.topic) === label,
              );
              const Icon = (
                review
                  ? [ClipboardList, TriangleAlert]
                  : [Route, FlaskRound, Percent]
              )[i];
              const active = (review ? state : topic) === label;
              return (
                <button
                  key={label}
                  className={"facet f" + (i + (review ? 1 : 0))}
                  aria-pressed={active}
                  onClick={() => {
                    (review ? setState : setTopic)(active ? "All" : label);
                  }}
                >
                  <Icon />
                  <b>{review ? (i ? "Flagged" : "Ready for review") : label}</b>
                  <strong>{subset.length}</strong>
                </button>
              );
            })}
            {review && (
              <button
                className="beginReview"
                disabled={!filtered.length}
                onClick={() => filtered.length && open(filtered[0].id)}
              >
                <ScanLine />
                Review first match
                <ArrowUpRight />
              </button>
            )}
          </div>
        )}
        <div className="row">
          <h2>{full ? "Recent questions" : filtered.length + " questions"}</h2>
          {full ? (
            <button className="text" onClick={full}>
              View all
              <ArrowRight />
            </button>
          ) : (
            <div className="actions">
              {[origin, state, topic, level].some((x) => x !== "All") && (
                <button
                  className="text clear-filter"
                  onClick={() => {
                    setTopic("All");
                    setLevel("All");
                    setState("All");
                    setOrigin("All");
                  }}
                >
                  Reset filters
                </button>
              )}
              <select
                aria-label="Generation version"
                value={origin}
                onChange={(e) => setOrigin(e.target.value)}
              >
                <option value="All">All versions</option>
                {hosted && <option value="3">Live drafts</option>}
                <option value="2">Constrained v2</option>
                <option value="1">Original v1</option>
              </select>
              {[topics, levels, Object.keys(states)].map((values, i) => (
                <select
                  aria-label={["Topic", "Difficulty", "Status"][i]}
                  key={i}
                  value={[topic, level, state][i]}
                  onChange={(e) =>
                    [setTopic, setLevel, setState][i](e.target.value)
                  }
                >
                  <option value="All">
                    {["All topics", "All levels", "All statuses"][i]}
                  </option>
                  {values.map((v) => (
                    <option key={v} value={v}>
                      {states[v] || v}
                    </option>
                  ))}
                </select>
              ))}
            </div>
          )}
        </div>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {table.getHeaderGroups()[0].headers.map((h) => (
                  <th key={h.id}>
                    {flexRender(h.column.columnDef.header, h.getContext())}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {table.getRowModel().rows.map((row) => (
                <tr
                  key={row.original.id}
                  tabIndex={0}
                  onKeyDown={(e) => e.key === "Enter" && open(row.original.id)}
                  onClick={() => open(row.original.id)}
                >
                  {row.getVisibleCells().map((c) => (
                    <td key={c.id}>
                      {flexRender(c.column.columnDef.cell, c.getContext())}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!filtered.length && (
          <div className="empty">No questions in this view</div>
        )}
      </section>
    </>
  );
}

function Studio({
  runs,
  models,
  notify,
  go,
}: {
  runs: Run[];
  models?: { models: string[]; default: string };
  notify: (s: string) => void;
  go: Nav;
}) {
  const { data: skills } = useQuery({
    queryKey: ["skills"],
    queryFn: () =>
      api<
        {
          id: number;
          topic: string;
          level: string;
          skill: string;
          core_level: string;
          alternate_level: string;
          direct: string;
          transfer: string;
        }[]
      >("skills"),
  });
  const [challenge, setChallenge] = useState(hosted);
  const [method, setMethod] = useState(-1),
    [variant, setVariant] = useState(-1);
  const [grid, setGrid] = useState([0, 0, 1, 0, 0, 0, 0, 0, 0]),
    [mode, setMode] = useState("Rerank"),
    [model, setModel] = useState(""),
    [focus, setFocus] = useState(""),
    [busy, setBusy] = useState(false);
  const key = useRef(crypto.randomUUID());
  const total = grid.reduce((a, b) => a + b, 0);
  const incompatible = method < 0 && variant === 0 && grid[5] > 0;
  const selected =
    (hosted && (model || "athena:4b")) ||
    (models?.models.includes(model) && model) ||
    models?.models.find((x) => x === models.default) ||
    models?.models[0] ||
    "";
  useEffect(() => {
    key.current = crypto.randomUUID();
  }, [grid, mode, focus, selected, method, variant]);
  const batchRequest = () => ({
    grid,
    model: selected,
    mode,
    focus,
    key: key.current,
    skill: method < 0 ? null : method,
    variant: variant < 0 ? null : variant,
  });
  const submit = async () => {
    if (hosted) {
      downloadFile(
        new Blob([JSON.stringify(batchRequest(), null, 2) + "\n"], {
          type: "application/json",
        }),
        "athena-batch.json",
      );
      notify("Batch settings downloaded · no questions generated");
      return;
    }
    setBusy(true);
    try {
      await api("batches", batchRequest());
      key.current = crypto.randomUUID();
      notify("Batch queued");
    } catch (e) {
      notify(String(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <Title
        title="Generation studio"
        description="Compose a batch or explore a challenge based on past-paper reasoning."
      />
      <div className="tabs">
        <button
          className={!challenge ? "picked" : ""}
          onClick={() => setChallenge(false)}
        >
          {hosted ? "Plan a local batch" : "Batch generation"}
        </button>
        <button
          className={challenge ? "picked" : ""}
          onClick={() => setChallenge(true)}
        >
          CAT challenge
        </button>
      </div>
      {challenge ? (
        <section className="card block">
          <Challenge
            local={!hosted}
            onReview={
              hosted
                ? async (q) => {
                    const { id } = await api<{ id: number }>("drafts", q);
                    await client.invalidateQueries({ queryKey: ["desk"] });
                    go(2);
                    notify("Added " + qid(id) + " to this tab’s review queue");
                  }
                : undefined
            }
          />
        </section>
      ) : (
        <div className="split">
          <section className="card block">
            <div className="row">
              <h2>Batch composition</h2>
              <div className="presets">
                <button
                  className="text"
                  onClick={() => {
                    setMethod(-1);
                    setVariant(-1);
                    setGrid([3, 3, 2, 2, 3, 3, 3, 2, 3]);
                  }}
                >
                  Balanced 24
                </button>
                <button
                  className="text"
                  onClick={() => {
                    setMethod(-1);
                    setVariant(-1);
                    setGrid([0, 0, 16, 0, 0, 16, 0, 0, 16]);
                  }}
                >
                  Hard 48
                </button>
              </div>
            </div>
            <div className="studio-picks">
              <label>
                Skill
                <select
                  aria-label="Select a skill"
                  value={method}
                  onChange={(e) => {
                    let n = Number(e.target.value);
                    setMethod(n);
                    if (n >= 0)
                      setGrid(
                        grid.map((_, j) => (j === Math.floor(n / 2) ? 1 : 0)),
                      );
                  }}
                >
                  <option value={-1}>Mix by topic and level</option>
                  {skills?.map((s) => (
                    <option value={s.id} key={s.id}>
                      {s.skill} · {s.level}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Question type
                <select
                  aria-label="Question type"
                  value={variant}
                  onChange={(e) => setVariant(+e.target.value)}
                >
                  <option value={-1}>Both types</option>
                  <option value={0}>Core problem</option>
                  <option value={1}>Alternate target</option>
                </select>
              </label>
            </div>
            {skills?.[method] && (
              <div className="method-preview">
                <strong>
                  {skills[method].topic} · Requested {skills[method].level}
                </strong>
                {variant !== 1 && (
                  <p>
                    Core · {skills[method].core_level} ·{" "}
                    {skills[method].direct.replaceAll(
                      "{noun}",
                      "the first ingredient",
                    )}
                  </p>
                )}
                {variant !== 0 && (
                  <p>
                    Alternate · {skills[method].alternate_level} ·{" "}
                    {skills[method].transfer.replaceAll(
                      "{noun}",
                      "the ingredient",
                    )}
                  </p>
                )}
              </div>
            )}
            <small>
              {method < 0
                ? "Each difficulty follows the shortest solution. Choose up to 48 questions."
                : "The grid sets quantity for this skill. The selected target determines difficulty."}
            </small>
            <div className="matrix">
              <span />
              {levels.map((l) => (
                <span key={l}>{l}</span>
              ))}
              {topics.flatMap((t, i) => [
                <strong key={t}>{t}</strong>,
                ...levels.map((l, j) => (
                  <input
                    key={t + l}
                    data-rank={grid[i * 3 + j] > 0 ? l : undefined}
                    disabled={
                      method >= 0 && Math.floor(method / 2) !== i * 3 + j
                    }
                    aria-label={t + " " + l}
                    type="number"
                    min="0"
                    max="48"
                    value={grid[i * 3 + j]}
                    onFocus={(e) => e.target.select()}
                    onChange={(e) =>
                      setGrid(
                        grid.map((x, k) =>
                          k === i * 3 + j
                            ? Math.max(0, Math.trunc(+e.target.value))
                            : x,
                        ),
                      )
                    }
                  />
                )),
              ])}
            </div>
            <label>
              Local model
              <select
                aria-label="Local model"
                value={selected}
                onChange={(e) => setModel(e.target.value)}
              >
                {(hosted ? ["athena:4b", "athena:9b"] : models?.models)?.map(
                  (m) => (
                    <option key={m}>{m}</option>
                  ),
                )}
              </select>
            </label>
            <label>
              Retrieval
              <select aria-label="Retrieval" value={mode} onChange={(e) => setMode(e.target.value)}>
                {["Hybrid", "Rerank", "Dense", "BM25"].map((m) => (
                  <option key={m}>{m}</option>
                ))}
              </select>
            </label>
            <label>
              Editorial focus
              <textarea
                value={focus}
                onChange={(e) => setFocus(e.target.value)}
                maxLength={180}
                placeholder="For example, use railway and logistics scenarios"
              />
            </label>
            {incompatible && (
              <div role="alert" className="warning">
                Hard mixtures require an alternate target.{" "}
                <button className="text" onClick={() => setVariant(-1)}>
                  Allow both types
                </button>
              </div>
            )}
            <p className="request-count">
              {total > 0 && total <= 48
                ? total * 2 + " model calls planned · retries extra"
                : "Choose 1 to 48 questions"}
            </p>
            {hosted && (
              <div className="batch-boundary">
                <strong>Local batch settings</strong>
                <p>
                  This downloads a configuration for the local studio, not a
                  sheet of generated questions. Batch generation needs the
                  local backend and the selected Ollama model.
                </p>
                <div className="batch-boundary-links">
                  <button className="text" onClick={() => setChallenge(true)}>
                    Generate one question here <ArrowRight />
                  </button>
                  <a
                    href="https://github.com/akashjadon04/athenaprep-quant/blob/main/docs/Setup.md#run-a-batch"
                    target="_blank"
                    rel="noreferrer"
                  >
                    Local batch setup <ArrowUpRight />
                  </a>
                </div>
              </div>
            )}
            <button
              className="primary wide"
              disabled={
                !selected || total < 1 || total > 48 || busy || incompatible
              }
              onClick={submit}
            >
              <Play />
              {hosted
                ? "Download batch settings (JSON)"
                : !selected
                  ? "Waiting for Ollama"
                  : total > 48
                    ? "Maximum 48 per batch"
                    : "Generate " +
                      total +
                      (total === 1 ? " question" : " questions")}
            </button>
          </section>
          <div className="compose-side">
            <MixPreview
              grid={grid}
              fixed={method >= 0 ? skills?.[method] : undefined}
              variant={variant}
            />
            <section className="card block">
              <h2>Batch history</h2>
              <button
                className="text history-audit"
                onClick={() => go(4, "hard")}
              >
                Inspect the recorded Hard run <ArrowRight />
              </button>
              {runs.length === 0 && (
                <div className="empty">
                  {hosted
                    ? "Local batch history stays on your workstation."
                    : "Your first run will appear here."}
                </div>
              )}
              {runs.map((r) => {
                const n = r.slots.filter((s) => s.status === "done").length;
                const run = active(r);
                return (
                  <div key={r.id} className="entry">
                    <div className="row">
                      <strong>Batch #{r.id}</strong>
                      <span>
                        {n} / {r.slots.length} complete
                      </span>
                    </div>
                    <small>
                      {stamp(r.created)} · {r.config.model} · {r.config.mode}
                    </small>
                    <small>
                      {r.slots.filter((s) => s.status === "running").length}{" "}
                      running ·{" "}
                      {r.slots.filter((s) => s.status === "queued").length}{" "}
                      queued ·{" "}
                      {r.slots.filter((s) => s.status === "failed").length}{" "}
                      failed ·{" "}
                      {r.slots.filter((s) => s.status === "cancelled").length}{" "}
                      cancelled
                    </small>
                    <progress value={n} max={r.slots.length} />
                    <div className="row">
                      <button className="text" onClick={() => go(3)}>
                        Question bank
                        <ArrowRight />
                      </button>
                      {n !== r.slots.length && (
                        <button
                          onClick={() =>
                            api(
                              "batches/" +
                                r.id +
                                "/" +
                                (run ? "cancel" : "resume"),
                              {},
                            )
                              .then(() => notify(run ? "Cancelled" : "Resumed"))
                              .catch((e) => notify(String(e)))
                          }
                        >
                          {run ? "Cancel" : "Resume"}
                        </button>
                      )}
                    </div>
                    {r.slots.some((s) => s.error) && (
                      <p className="warning">
                        {r.slots.find((s) => s.error)?.error}
                      </p>
                    )}
                  </div>
                );
              })}
            </section>
          </div>
        </div>
      )}
    </>
  );
}

function Releases({
  go,
  data,
  notify,
}: {
  data: Desk;
  go: Nav;
  notify: (s: string) => void;
}) {
  const ready = data.questions
    .filter((x) => x.status === "approved")
    .sort((a, b) => a.id - b.id);
  const [size, setSize] = useState("10");
  const [customCount, setCustomCount] = useState("10");
  const [manualIds, setManualIds] = useState<number[] | null>(null);
  const [paperTopic, setPaperTopic] = useState("");
  const [paperLevel, setPaperLevel] = useState("");
  const [creating, setCreating] = useState(false);
  const count = Number(size === "custom" ? customCount : size);
  const validCount = Number.isSafeInteger(count) && count > 0 && count <= 48;
  const matching = ready.filter((q) =>
    (!paperTopic || q.topic === paperTopic) && (!paperLevel || q.level === paperLevel),
  );
  const readyById = new Map(ready.map((q) => [q.id, q]));
  const selected = manualIds
    ? manualIds.flatMap((id) => readyById.get(id) ?? [])
    : validCount ? matching.slice(0, count) : [];
  function moveSelected(index: number, by: -1 | 1) {
    const ids = selected.map(({ id }) => id);
    const next = index + by;
    if (next < 0 || next >= ids.length) return;
    [ids[index], ids[next]] = [ids[next], ids[index]];
    setManualIds(ids);
  }
  const canCreate = validCount && count <= ready.length &&
    selected.length === count && data.user === "reviewer" && !creating;

  async function createPaper() {
    if (!canCreate) return;
    setCreating(true);
    try {
      const release = await api<{ digest: string }>("releases", {
        ids: selected.map(({ id }) => id),
      });
      await client.invalidateQueries();
      document.getElementById("paper-release-" + release.digest)?.scrollIntoView({
        block: "nearest",
      });
      notify("Paper ready in release history");
    } catch (e) {
      notify(String(e));
    } finally {
      setCreating(false);
    }
  }

  const download = async (
    id: number, kind: "student" | "instructor", fmt: "pdf" | "json",
  ) => {
    try {
      const path = "releases/" + id + "/" + kind + "/";
      const file = hosted && fmt === "pdf"
        ? await import("./release-pdf").then(async ({ releasePdf }) => {
            const response = await request(path + "json");
            return releasePdf(await response.json(), id, kind);
          })
        : await (await request(path + fmt)).blob();
      downloadFile(file, "athena-" + id + "-" + kind + "." + fmt);
    } catch (e) {
      notify(String(e));
    }
  };

  async function openPrintable(id: number, kind: "student" | "instructor") {
    const preview = window.open("", "_blank");
    if (!preview) {
      notify("Allow pop-ups to open the print preview, or use the direct PDF download.");
      return;
    }
    preview.opener = null;
    preview.document.title = "Opening AthenaPrep print preview";
    preview.document.body.textContent = "Opening the approved release…";
    try {
      const [template, response] = await Promise.all([
        import("./paper-template"),
        request("releases/" + id + "/" + kind + "/json"),
      ]);
      const rows = await response.json();
      if (!preview.closed) await template.openReleasePaper(rows, id, kind, preview);
    } catch (e) {
      preview.close();
      notify(String(e));
    }
  }
  return (
    <>
      <Title
        title="Releases"
        description="Build a question paper from current approved revisions."
      />
      <section className="card block paper-builder" aria-labelledby="paper-builder-heading">
        <div className="paper-builder-intro">
          <div>
            <p className="paper-builder-kicker">PRINTABLE EXAM MATERIAL</p>
            <h2 id="paper-builder-heading">Paper builder</h2>
            <p>Pick approved questions. Open the student paper or instructor booklet to print or save as PDF.</p>
          </div>
          <div className="paper-example-links">
            <a href="/sample-question-paper.html" target="_blank" rel="noopener noreferrer">Example question paper <ArrowUpRight /></a>
            <a href="/sample-answer-booklet.html" target="_blank" rel="noopener noreferrer">Example answer booklet <ArrowUpRight /></a>
          </div>
        </div>
        <fieldset className="paper-size">
          <legend>Questions per paper</legend>
          <div className="paper-size-controls">
            {["10", "15", "20", "24", "custom"].map((value) => (
              <label key={value} className="paper-size-option">
                <input type="radio" name="paper-size" value={value} checked={size === value}
                  onChange={() => { setSize(value); setManualIds(null); }} />
                <span>{value === "custom" ? "Custom" : value}</span>
              </label>
            ))}
            {size === "custom" && (
              <label className="paper-custom-count">
                <span>Custom question count</span>
                <input type="number" min={1} max={48} step={1} value={customCount} onChange={(e) => {
                  setCustomCount(e.target.value);
                  setManualIds(null);
                }} />
              </label>
            )}
          </div>
        </fieldset>
        <p className="paper-builder-count" aria-live="polite">
          <strong>{selected.length}{validCount ? " / " + count : ""} selected</strong>
          {" · "}{ready.length} approved available
          {!validCount ? " · Enter a whole number from 1 to 48." :
            count > ready.length ? ` · Approve ${count - ready.length} more to make this paper.` :
            selected.length !== count ? ` · Select exactly ${count} questions.` : ""}
        </p>
        {ready.length > 0 && (
          <details className="paper-pick">
            <summary>Choose individual questions</summary>
            <div className="paper-pick-controls">
              <label>Topic
                <select value={paperTopic} onChange={(e) => setPaperTopic(e.target.value)}>
                  <option value="">All topics</option>
                  {topics.map((topic) => <option key={topic}>{topic}</option>)}
                </select>
              </label>
              <label>Difficulty
                <select value={paperLevel} onChange={(e) => setPaperLevel(e.target.value)}>
                  <option value="">All difficulties</option>
                  {levels.map((level) => <option key={level}>{level}</option>)}
                </select>
              </label>
              <button type="button" onClick={() => setManualIds(null)}>Use first {validCount ? count : ""} matching</button>
              <button type="button" onClick={() => setManualIds([])}>Clear selection</button>
            </div>
            <div className="paper-pick-list">
              {!matching.length && <p>No approved questions match these filters.</p>}
              {matching.map((q) => {
                const checked = selected.some(({ id }) => id === q.id);
                return (
                  <label className="paper-pick-row" key={q.id}>
                    <input type="checkbox" checked={checked}
                      disabled={!checked && (!validCount || selected.length >= count)}
                      onChange={() => setManualIds(
                        checked ? selected.filter(({ id }) => id !== q.id).map(({ id }) => id)
                          : [...selected.map(({ id }) => id), q.id],
                      )} />
                    <span><strong>{qid(q.id)} · {q.topic} · {q.level}</strong><span>{q.stem}</span></span>
                  </label>
                );
              })}
            </div>
            {selected.length > 0 && (
              <ol className="paper-order" aria-label="Question order">
                {selected.map((q, index) => (
                  <li key={q.id}>
                    <span>{qid(q.id)} · {q.topic} · {q.level}</span>
                    <button type="button" aria-label={`Move ${qid(q.id)} up`} disabled={!index} onClick={() => moveSelected(index, -1)}>↑</button>
                    <button type="button" aria-label={`Move ${qid(q.id)} down`} disabled={index === selected.length - 1} onClick={() => moveSelected(index, 1)}>↓</button>
                  </li>
                ))}
              </ol>
            )}
          </details>
        )}
        <button type="button" className="primary" disabled={!canCreate} onClick={createPaper}>
          <PackageOpen />
          {creating ? "Creating paper…" : validCount ? `Create ${count}-question paper` : "Create paper"}
        </button>
      </section>
      <section className="card block">
        <h2>Release history</h2>
        <div className="dispatch">
          {(
            [
              [
                ClipboardList,
                "In review",
                "review",
                "Check the wording and solve each item.",
              ],
              [
                ShieldCheck,
                "Approved",
                "approved",
                "Confirm the key and grade the solution before export.",
              ],
              [
                FileCheck2,
                "Snapshots",
                "",
                hosted
                  ? "Printable student papers, instructor booklets and JSON in this tab."
                  : "Printable student papers, instructor booklets and JSON files.",
              ],
            ] as const
          ).map(([Icon, title, k, description], i) => (
            <div key={i}>
              <Icon />
              <strong>
                {k
                  ? data.questions.filter((q) => q.status === k).length
                  : data.releases.length}
              </strong>
              <b>{String(title)}</b>
              <p>{String(description)}</p>
            </div>
          ))}
        </div>
        {!data.releases.length && (
          <div className="dispatch-note">
            <div>
              <strong>
                {ready.length
                  ? "Ready for a first snapshot"
                  : "No releases yet"}
              </strong>
              <p>
                {ready.length
                  ? "Create a paper above to lock the selected revisions."
                  : "Solve and grade a question to make it eligible for release."}
              </p>
            </div>
            <button onClick={() => go(2, "review")}>
              Open review desk <ArrowRight />
            </button>
          </div>
        )}
        {data.releases.map((r) => {
          const valid = r.manifest.every((m) =>
            ready.some(
              (q) =>
                q.id === m.id &&
                q.digest === m.digest &&
                q.revision === m.revision,
            ),
          );
          return (
            <div key={r.id} id={"paper-release-" + r.digest} className="entry">
              <div className="row">
                <h3>
                  Release {r.id} · {r.manifest.length} questions
                </h3>
                <code>{r.digest.slice(0, 12)}</code>
              </div>
              <small>{stamp(r.created)}</small>
              <details>
                <summary>Included revisions</summary>
                {r.manifest.map((m) => (
                  <p key={m.id}>
                    {qid(m.id)} · Revision {m.revision}
                  </p>
                ))}
              </details>
              {valid ? (
                <>
                <div className="actions paper-open-actions">
                  <button type="button" className="primary" onClick={() => openPrintable(r.id, "student")}>
                    <BookOpen /> Open question paper
                  </button>
                  <button type="button" onClick={() => openPrintable(r.id, "instructor")}>
                    <BookOpen /> Open answer booklet
                  </button>
                </div>
                <details className="paper-download-alternatives">
                  <summary>Direct PDF and JSON downloads</summary>
                  <div className="actions">
                  {(["student", "instructor"] as const).flatMap((k) =>
                    (["pdf", "json"] as const).map((f) => (
                      <button key={k + f} onClick={() => download(r.id, k, f)}>
                        <Download />
                        {k} {f.toUpperCase()}
                      </button>
                    )),
                  )}
                  </div>
                </details>
                </>
              ) : (
                <Badge s="withdrawn" />
              )}
            </div>
          );
        })}
      </section>
    </>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <App />
  </QueryClientProvider>,
);
