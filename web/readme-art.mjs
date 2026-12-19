// Render the same vector skyline used in the studio. GitHub images run no JS.
import { readFile, writeFile, mkdtemp, rm } from "node:fs/promises";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ts from "typescript";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

const dir = await mkdtemp(".art-");
try {
  const module = resolve(dir, "landscape.mjs");
  const code = await readFile("src/landscape.tsx", "utf-8");
  const { outputText } = ts.transpileModule(code, {
    compilerOptions: {
      jsx: ts.JsxEmit.ReactJSX,
      target: ts.ScriptTarget.ES2022,
      module: ts.ModuleKind.ESNext,
    },
  });
  await writeFile(module, outputText);
  const { Owl, Skyline } = await import(pathToFileURL(module));
  const markup = (c) => renderToStaticMarkup(createElement(c));
  const skyline = markup(Skyline)
    .match(/<svg[\s\S]*<\/svg>/)[0]
    .replace("<svg ", '<svg x="158" y="-19" width="1100" height="330" ');
  const owl = markup(Owl).replace(
    "<svg ",
    '<svg x="53" y="32" width="46" height="46" ',
  );
  const stars = Array.from(
    { length: 65 },
    (_, k) =>
      `<circle cx="${(83 * k + 17) % 740}" cy="${(37 * k * k + 43) % 286}" r="${k % 3 === 0 ? 1.6 : 1}" fill="#ffedc3" opacity="${0.13 + 0.1 * (k % 4)}"/>`,
  ).join("");
  const header = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="294" viewBox="0 0 1200 294" role="img" aria-labelledby="title">
  <title id="title">AthenaPrep · CAT Quant Question Studio · AI Engineer prototype</title>
  <defs>
    <clipPath id="rounded"><rect width="1200" height="294" rx="24"/></clipPath>
    <linearGradient id="cover"><stop stop-color="#1c153e"/><stop offset=".25" stop-color="#2d2056"/><stop offset=".45" stop-color="#31215d" stop-opacity=".96"/><stop offset=".71" stop-color="#332264" stop-opacity="0"/></linearGradient>
  </defs>
  <style>
  text {font-family:Arial,Helvetica,sans-serif;fill:white}
  .lunar {display:none}
  @media (prefers-reduced-motion:no-preference) {
    .solar-dial {transform-origin:683px 119px; animation:turn 75s linear infinite}
    .starpoint {animation:spark 3s ease-in-out infinite alternate}
    .starpoint:nth-child(3n+1){animation-delay:-1.2s}
    .falling-star {animation:shoot 10s linear infinite}
    .ray {animation:signal 5s linear infinite}
  }
  @keyframes turn {to {transform:rotate(360deg)}}
  @keyframes spark {from {opacity:.22} to {opacity:1}}
  @keyframes shoot {0%,80%{transform:translate(725px,-40px);opacity:0}86%{opacity:1}98%,100%{transform:translate(460px,55px);opacity:0}}
  @keyframes signal {to {stroke-dashoffset:-500}}
  </style>
  <g clip-path="url(#rounded)">
  <rect width="1200" height="294" fill="#231740"/>
  ${skyline}
  <rect width="1200" height="294" fill="url(#cover)"/>${stars}
  ${owl}
  <text x="113" y="61" style="font-size:16px;font-weight:700;letter-spacing:3.6px;fill:#ffdcad">AI ENGINEER  /  RETRIEVAL &amp; EVALUATION</text>
  <text x="54" y="152" style="font-weight:700;font-size:77px;letter-spacing:-3px">AthenaPrep</text>
  <text x="57" y="198" style="font-size:29px;fill:#f5e9ff;letter-spacing:.15px">CAT Quant Question Studio</text>
  <path d="M61 250H425" stroke="#9989c7" stroke-width="1.7" opacity=".6"/>
  <path class="ray" d="M61 250H425" stroke="#ffda93" stroke-dasharray="48 452" stroke-width="2.2" stroke-linecap="round"/>
  <g fill="#ffd48d"><circle cx="61" cy="250" r="4"/><circle cx="244" cy="250" r="4"/><circle cx="425" cy="250" r="4"/></g>
  <text x="448" y="255" style="font-size:15px;font-weight:bold;letter-spacing:3px;fill:#ffdbab">PROTOTYPE</text>
  </g></svg>`;
  await writeFile("../docs/Studio.svg", header);
} finally {
  await rm(dir, { recursive: true, force: true });
}
