/// <reference types="vite/client" />
import { jsPDF } from "jspdf";
import regularFont from "../../app/fonts/DejaVuSans.ttf?url";
import boldFont from "../../app/fonts/DejaVuSans-Bold.ttf?url";

export type ReleaseAudience = "student" | "instructor";
type ReleaseQuestion = {
  id: number;
  stem: string;
  options: string[];
  unit: string;
  key?: number;
  steps?: string[];
};
type TextStyle = { size?: number; bold?: boolean; color?: string; fill?: boolean };

let fontFiles: Promise<[string, string]> | undefined;
async function base64(url: string): Promise<string> {
  const response = await fetch(url);
  if (!response.ok) throw Error("Could not load the PDF fonts. Try again.");
  const bytes = new Uint8Array(await response.arrayBuffer());
  let binary = "";
  for (let i = 0; i < bytes.length; i += 8192)
    binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return btoa(binary);
}

export async function releasePdf(
  rows: ReleaseQuestion[],
  releaseId: number,
  audience: ReleaseAudience,
): Promise<Blob> {
  fontFiles ??= Promise.all([base64(regularFont), base64(boldFont)]).catch((error) => {
    fontFiles = undefined;
    throw error;
  });
  const [regular, bold] = await fontFiles;
  const pdf = new jsPDF({ format: "a4", unit: "mm", compress: true, putOnlyUsedFonts: true });
  pdf.addFileToVFS("DejaVuSans.ttf", regular);
  pdf.addFileToVFS("DejaVuSans-Bold.ttf", bold);
  pdf.addFont("DejaVuSans.ttf", "Athena", "normal");
  pdf.addFont("DejaVuSans-Bold.ttf", "Athena", "bold");
  const instructor = audience === "instructor";
  const title = instructor ? "Instructor answer sheet" : "Student question sheet";
  pdf.setProperties({ title: "AthenaPrep Quant | " + title, author: "AthenaPrep Quant Studio" });

  const ink = "#1f2740", slate = "#465169", violet = "#5436a6", pale = "#f2edfd", border = "#e1ddec";
  const width = pdf.internal.pageSize.getWidth(), height = pdf.internal.pageSize.getHeight();
  const left = 19, body = width - left * 2, top = 25, bottom = height - 23;
  let y = top;
  function page(add = false) {
    if (add) pdf.addPage();
    pdf.setFont("Athena", "bold");
    pdf.setFontSize(9);
    pdf.setTextColor(violet);
    pdf.text("ATHENAPREP  /  QUANT STUDIO", left, 13);
    pdf.setDrawColor(border);
    pdf.line(left, 17, width - left, 17);
    y = top;
  }
  function layout(text: string, { size = 10, bold = false, color = ink, fill = false }: TextStyle = {}) {
    pdf.setFont("Athena", bold ? "bold" : "normal");
    pdf.setFontSize(size);
    pdf.setTextColor(color);
    const pad = fill ? 2 : 0;
    const lines: string[] = pdf.splitTextToSize(text, body - pad * 2);
    return { lines, step: Math.max(size * 0.48, 4.3), pad };
  }
  function draw(text: string, style?: TextStyle) {
    const { lines, step, pad } = layout(text, style);
    for (const part of lines) {
      if (y + step + pad * 2 > bottom) {
        page(true);
        layout(text, style);
      }
      if (pad) {
        pdf.setFillColor(pale);
        pdf.rect(left, y, body, step + pad * 2, "F");
      }
      pdf.text(part, left + pad, y + pad + step * 0.77);
      y += step + pad * 2;
    }
  }

  page();
  draw("CAT QUANT  /  APPROVED RELEASE", { size: 9, bold: true, color: violet });
  y += 3;
  draw(title, { size: 23, bold: true });
  draw(`Release ${releaseId}  •  ${rows.length} ${rows.length === 1 ? "question" : "questions"}`, { color: slate });
  y += 3;
  draw(instructor ? "Use the marked choice and worked steps to review each solution."
                  : "Choose one answer per question. Show your working separately.", { color: slate });
  if (!instructor) {
    y += 3;
    draw("Name: ______________________________    Date: _______________", { color: slate });
  }
  y += 8;
  for (const [index, row] of rows.entries()) {
    const options = row.options.map((answer, i) =>
      `${"ABCD"[i]}.  ${answer}${row.unit ? " " + row.unit : ""}`);
    const content: [string, TextStyle?][] = [
      [`QUESTION ${String(index + 1).padStart(2, "0")}  /  Q${row.id}`, { size: 9, bold: true, color: violet }],
      [row.stem, { size: 11, bold: true }],
      ...options.map((option): [string] => [option]),
    ];
    if (instructor) {
      if (row.key === undefined || options[row.key] === undefined || !row.steps?.length)
        throw Error("This release is missing an instructor solution.");
      content.push([`Correct answer  /  ${options[row.key]}`, { bold: true, fill: true, color: violet }],
                   ["WORKED SOLUTION", { size: 8, bold: true, color: slate }],
                   ...row.steps.map((step, i): [string] => [`${i + 1}.  ${step}`]));
    }
    const needed = content.reduce((sum, [value, style]) => {
      const { lines, step, pad } = layout(value, style);
      return sum + lines.length * (step + pad * 2);
    }, 0);
    if (y > top && y + Math.min(needed + 4, bottom - top) > bottom) page(true);
    for (const [value, style] of content) draw(value, style);
    y += 2;
    if (y + 4 < bottom) {
      pdf.setDrawColor(border);
      pdf.line(left, y, width - left, y);
    }
    y += 5;
  }
  const pages = pdf.getNumberOfPages();
  for (let i = 1; i <= pages; i++) {
    pdf.setPage(i);
    pdf.setDrawColor(border);
    pdf.line(left, height - 18, width - left, height - 18);
    pdf.setFont("Athena", "normal");
    pdf.setFontSize(8);
    pdf.setTextColor(slate);
    pdf.text(`Release ${releaseId}  /  ${instructor ? "Instructor" : "Student"} edition`, left, height - 12);
    pdf.text(`${i} / ${pages}`, width - left, height - 12, { align: "right" });
  }
  return pdf.output("blob");
}
