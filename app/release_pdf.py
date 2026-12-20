"""Release PDFs share the export endpoint's snapshot and access checks."""

from pathlib import Path

from fpdf import FPDF
from fpdf.enums import MethodReturnValue, WrapMode

INK = (31, 39, 64)
SLATE = (70, 81, 105)
VIOLET = (84, 54, 166)
PALE = (242, 237, 253)
LINE = (225, 221, 236)


class ReleasePDF(FPDF):
    def __init__(self, release_id, audience):
        super().__init__(format="A4")
        self.release_id = release_id
        self.audience = audience
        self.set_margins(19, 23, 19)
        self.set_auto_page_break(True, 22)
        fonts = Path(__file__).with_name("fonts")
        self.add_font("Athena", fname=fonts / "DejaVuSans.ttf")
        self.add_font("Athena", "B", fonts / "DejaVuSans-Bold.ttf")
        self.set_title("AthenaPrep Quant | " + audience.title() + " Release")
        self.set_author("AthenaPrep Quant Studio")
        self.alias_nb_pages()

    def header(self):
        self.set_y(9)
        self.set_font("Athena", "B", 9)
        self.set_text_color(*VIOLET)
        self.cell(0, 5, "ATHENAPREP  /  QUANT STUDIO")
        self.set_draw_color(*LINE)
        self.line(19, 17, self.w - 19, 17)
        self.set_y(24)

    def footer(self):
        self.set_y(-15)
        self.set_draw_color(*LINE)
        self.line(19, self.y - 3, self.w - 19, self.y - 3)
        self.set_font("Athena", size=8)
        self.set_text_color(*SLATE)
        self.cell(105, 5, f"Release {self.release_id}   /   {self.audience.title()} edition")
        self.cell(0, 5, f"{self.page_no()} / {{nb}}", align="R")


def as_pdf(rows, release_id, audience):
    """Render the public question fields, adding keys only for instructors."""
    pdf = ReleasePDF(release_id, audience)
    pdf.add_page()
    instructor = audience == "instructor"

    def line(text, *, size=10, height=5.3, bold=False, color=INK, fill=False, measure=False):
        pdf.set_font("Athena", "B" if bold else "", size)
        pdf.set_text_color(*color)
        if fill:
            pdf.set_fill_color(*PALE)
        return pdf.multi_cell(
            0, height, str(text), new_x="LMARGIN", new_y="NEXT",
            fill=fill, wrapmode=WrapMode.WORD, dry_run=measure,
            output=MethodReturnValue.HEIGHT if measure else MethodReturnValue.PAGE_BREAK,
        )

    line("CAT QUANT  /  APPROVED RELEASE", size=9, bold=True, color=VIOLET)
    pdf.ln(3)
    line("Instructor answer sheet" if instructor else "Student question sheet",
         size=23, height=12, bold=True)
    line(f"Release {release_id}  •  {len(rows)} {'question' if len(rows) == 1 else 'questions'}",
         color=SLATE)
    pdf.ln(3)
    if instructor:
        line("Use the marked choice and worked steps to review each solution.", color=SLATE)
    else:
        line("Choose one answer per question. Show your working separately.", color=SLATE)
        pdf.ln(3)
        line("Name: ______________________________    Date: _______________", color=SLATE)
    pdf.ln(7)

    for index, row in enumerate(rows, 1):
        label = f"QUESTION {index:02d}  /  Q{row['id']}"
        opts = [f"{chr(65 + i)}.  {opt}{(' ' + row['unit']) if row['unit'] else ''}"
                for i, opt in enumerate(row["options"])]
        block = [(label, dict(size=9, height=5, bold=True, color=VIOLET)),
                 (row["stem"], dict(size=11, height=5.7, bold=True)),
                 *[(opt, {}) for opt in opts]]
        if instructor:
            key = row["key"]
            block.extend([(f"Correct answer  /  {opts[key]}", dict(bold=True, color=VIOLET, fill=True)),
                          ("WORKED SOLUTION", dict(size=8, height=5, bold=True, color=SLATE))])
            block.extend((f"{i}.  {step}", {}) for i, step in enumerate(row["steps"], 1))
        # Keep normal questions intact. Very long sections retain automatic line-level pagination.
        measured = sum(line(value, measure=True, **style) for value, style in block)
        if pdf.will_page_break(min(measured + 4, pdf.h - 24 - pdf.b_margin)):
            pdf.add_page()
        for value, style in block:
            line(value, **style)
        pdf.ln(2)
        if not pdf.will_page_break(5):
            pdf.set_draw_color(*LINE)
            pdf.line(pdf.l_margin, pdf.y, pdf.w - pdf.r_margin, pdf.y)
        pdf.ln(5)
    return bytes(pdf.output())
