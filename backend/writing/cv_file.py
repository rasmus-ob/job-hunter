from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from writing.write import Cv, Entry

FONTS = Path(__file__).parent / "fonts"
BLACK = (33, 37, 41)
GRAY = (108, 117, 125)
BLUE = (31, 78, 121)
PERIOD_WIDTH = 40  # Millimetres kept free for the dates on the right


def cv_to_text(cv: Cv) -> str:
    """Return the CV as plain text, easy to copy and change."""
    blocks = ["\n".join(line for line in [cv.name, *cv.contact] if line), cv.summary]
    for section in cv.sections:
        blocks.append(section.heading.upper())
        for entry in section.entries:
            top = ", ".join(part for part in (entry.title, entry.place, entry.period) if part)
            blocks.append("\n".join(line for line in (top, entry.details) if line))
    return "\n\n".join(block for block in blocks if block)


def cv_to_pdf(cv: Cv, path: Path) -> None:
    """Draw the CV on A4 and save it as a PDF."""
    pdf = FPDF(format="A4")
    pdf.add_font("Carlito", "", FONTS / "Carlito-Regular.ttf")
    pdf.add_font("Carlito", "B", FONTS / "Carlito-Bold.ttf")
    pdf.set_margins(22, 20)
    pdf.c_margin = 0  # Line the text up with the lines under the headings
    pdf.set_auto_page_break(True, margin=18)
    pdf.set_title(f"CV {cv.name}".strip())
    pdf.add_page()

    _line(pdf, cv.name or "CV", size=26, style="B", color=BLUE)
    _line(pdf, "   |   ".join(cv.contact), size=11, color=GRAY)
    pdf.ln(3)
    _line(pdf, cv.summary, size=11.5)

    for section in cv.sections:
        # Keep the heading on the same page as its first entry
        if pdf.will_page_break(30):
            pdf.add_page()
        pdf.ln(5)
        _line(pdf, section.heading, size=14, style="B", color=BLUE)
        pdf.set_draw_color(*BLUE)
        pdf.line(pdf.l_margin, pdf.y, pdf.w - pdf.r_margin, pdf.y)
        pdf.ln(2)
        for entry in section.entries:
            # Try the entry first, and start a new page if it would be split
            with pdf.offset_rendering() as trial:
                _entry(trial, entry)
            if trial.page_break_triggered:
                pdf.add_page()
            _entry(pdf, entry)

    pdf.output(str(path))


def _entry(pdf: FPDF, entry: Entry) -> None:
    # Title first, then the dates: recruitment systems read the text in this order
    top = pdf.y
    _line(pdf, entry.title or entry.place, style="B", width=pdf.epw - PERIOD_WIDTH)
    after_title = pdf.y
    if entry.period:
        pdf.set_xy(pdf.w - pdf.r_margin - PERIOD_WIDTH, top)
        _line(pdf, entry.period, size=10.5, color=GRAY, align="R")
        pdf.set_y(max(pdf.y, after_title))

    if entry.title:
        _line(pdf, entry.place, size=10.5, color=GRAY)
    _line(pdf, entry.details)
    pdf.ln(2)


def _line(pdf, text, size=11, style="", color=BLACK, width=0, align="L") -> None:
    """Write text that wraps, and move to the next line. Empty text takes no space."""
    if not text:
        return
    pdf.set_font("Carlito", style, size)
    pdf.set_text_color(*color)
    pdf.multi_cell(width, size * 0.48, text, align=align, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
