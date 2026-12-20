import { PAPER_ORBIT, PAPER_STYLE } from "./paper-style";

type Audience = "student" | "instructor";
type Row = {
  id?: string | number;
  stem: string;
  unit?: string;
  options: string[] | Record<string, string>;
  key?: number;
  correct?: string;
  steps?: string[];
  solution?: string[];
  skill?: string;
  level?: string;
  option_notes?: string[];
};

const labels = ["A", "B", "C", "D"];
const html = (v: unknown) => String(v ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!,
);
const num = (n: number) => String(n).padStart(2, "0");
const options = (row: Row): string[] => {
  if (Array.isArray(row.options)) return row.options;
  const choices = row.options;
  return labels.map((letter) => choices[letter]);
};
const key = (row: Row) => typeof row.key === "number" ? row.key : labels.indexOf(row.correct ?? "");
const values = (row: Row) => row.steps ?? row.solution ?? [];
const value = (option: string, unit?: string): string =>
  !unit ? option : unit === "Rs" || unit === "₹" ? "₹" + option : option + " " + unit;

const motionDiagram = `<figure class="diagram"><svg viewBox="0 0 430 49" role="img" aria-label="Two equal-distance legs with a stop between them" xmlns="http://www.w3.org/2000/svg">
<path d="M37 22H193M237 22H393" stroke="#865bc9" stroke-width="3" stroke-linecap="round"/>
<circle cx="37" cy="22" r="4" fill="#865bc9"/><circle cx="393" cy="22" r="4" fill="#865bc9"/>
<rect x="202" y="11" width="26" height="23" rx="6" fill="#f9e4d8"/>
<path d="M212 16v13m6-13v13" stroke="#a65437" stroke-width="2" stroke-linecap="round"/>
<g fill="#3d2b57" font-family="Jakarta,sans-serif" font-size="9" font-weight="700" text-anchor="middle">
<text x="115" y="40">Leg 1 · equal distance</text><text x="215" y="46">Halt</text><text x="315" y="40">Leg 2 · equal distance</text></g></svg>
<figcaption>Route schematic · the two legs represent equal distances</figcaption></figure>`;
function diagram(stem: string) {
  // Draw only a relation explicitly stated in the stem; never derive or leak the key.
  return /two legs of equal distance/i.test(stem) && /(?:halt|stop)/i.test(stem)
    ? motionDiagram : "";
}

function split(rows: Row[], audience: Audience) {
  const result: { row: Row; index: number }[][] = [];
  let current: { row: Row; index: number }[] = [], tokens = 0;
  rows.forEach((row, index) => {
    const estimate = row.stem.length + (audience === "instructor" ? values(row).join("").length : 0) +
      (diagram(row.stem) ? 120 : 0);
    const maxCount = audience === "instructor" ? 4 : result.length ? 4 : 3;
    const textBudget = audience === "instructor" ? (result.length ? 2300 : 1750) : 1430;
    if (current.length && (current.length >= maxCount || tokens + estimate > textBudget)) {
      result.push(current); current = []; tokens = 0;
    }
    current.push({ row, index });
    tokens += estimate;
  });
  if (current.length) result.push(current);
  return result;
}

export function releasePaperHtml(rows: Row[], releaseId: number | string, audience: Audience) {
  if (!rows.length || rows.some((r) => !r.stem || options(r).length !== 4 || options(r).some((o) => !o))) {
    throw Error("This release does not contain a complete question set.");
  }
  const instructor = audience === "instructor";
  if (instructor && rows.some((r) => key(r) < 0 || key(r) > 3 || !values(r).length)) {
    throw Error("This release is missing an instructor solution.");
  }
  const title = instructor ? "Answer booklet" : "Question paper";
  const group = split(rows, audience);
  const set = "AP-QS-" + html(releaseId);
  const markup = group.map((page, i) => {
    const lead = !i ? `<section class="hero">${PAPER_ORBIT}<p class="eyebrow">${instructor ? "Instructor edition" : "Practice paper"} · Release ${html(releaseId)}</p><h1>${title}</h1><p>${instructor ? "Quick key and worked solutions for the matching question paper." : "Quantitative reasoning. One correct choice per question."}</p></section>
      ${instructor ? `<p class="eyebrow">Quick answer key</p><div class="answer-grid">${rows.map((q,n)=>`<div class="keycell"><small>Q${num(n+1)}</small><strong>${labels[key(q)]}</strong></div>`).join("")}</div>`
      : `<div class="stats"><div class="stat"><b>${rows.length} question${rows.length===1 ? "" : "s"}</b><small>Multiple choice</small></div><div class="stat"><b>Four choices</b><small>One answer per item</small></div><div class="stat"><b>CAT Quant</b><small>Practice material</small></div></div><div class="candidate"><span>Name</span><span>Date</span></div><div class="inset"><b>Instructions</b><span>Choose A, B, C, or D. Keep your working separately. Diagrams are schematic.</span></div>`}` : "";
    const blocks = page.map(({row,index}) => {
      const n = num(index+1);
      const opts = options(row);
      if (!instructor) {
        return `<article class="question"><span class="qid">Q${n}</span><div><h3 class="stem">${html(row.stem)}</h3>${diagram(row.stem)}<div class="choices">${opts.map((o,j)=>`<div class="choice"><b>${labels[j]}</b><span>${html(value(o,row.unit))}</span></div>`).join("")}</div></div></article>`;
      }
      return `<article class="answer"><span class="qid">Q${n}</span><div><div class="a-top"><h3>${html(row.skill || "Worked solution")}</h3><span class="result"><b>${labels[key(row)]}</b> ${html(value(opts[key(row)],row.unit))}</span></div><p class="a-body"><strong>${html(row.stem)}</strong></p><ol class="steps">${values(row).map((line)=>`<li>${html(line)}</li>`).join("")}</ol></div></article>`;
    }).join("");
    const header = `<header class="folio"><div class="brand"><b aria-hidden="true">✦</b><span>AthenaPrep<small>QUANT STUDIO</small></span></div><span class="badge">${instructor ? "INSTRUCTOR COPY" : "STUDENT COPY"}</span></header>`;
    const section = instructor ? "Worked solutions" : "Quant reasoning";
    const range = `Q${num(page[0].index+1)} – Q${num(page[page.length-1].index+1)}`;
    return `<section class="sheet">${header}${lead}<div class="${i ? "subhead" : "sec-head"}"><h2>${section}</h2><span class="rangetag">${range}</span></div>${blocks}<footer class="page-foot"><span>${set} · ${title}</span><span>Approved revision snapshot</span><span>${num(i+1)} / ${num(group.length)}</span></footer></section>`;
  }).join("");
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AthenaPrep · ${title} · ${set}</title><style>${PAPER_STYLE}
  .steps{padding-left:1.4rem;margin:.35rem 0 0;font-size:12px;line-height:1.5}.steps li+li{margin-top:.2rem}
  .sheet{padding-bottom:8mm;display:flex;flex-direction:column}.page-foot{position:static;margin-top:auto;padding-top:1.8mm}
  @media print{.sheet{height:auto;min-height:296.8mm}.page-foot{position:static}}
  </style></head><body><div class="toolbar"><small>ATHENAPREP · RELEASE PREVIEW</small><button id="save-paper" type="button">Print / save PDF</button></div><main>${markup}</main></body></html>`;
}

export function openReleasePaper(rows: Row[], releaseId: number | string, audience: Audience, target: Window) {
  const markup = releasePaperHtml(rows, releaseId, audience);
  const doc = target.document;
  doc.open();
  doc.write(markup);
  doc.close();
  target.opener = null;
  doc.getElementById("save-paper")?.addEventListener("click", () => target.print());
  target.focus();
}
