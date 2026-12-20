"""Build a compact PDF from the project's small Markdown subset using Matplotlib."""
from pathlib import Path
import textwrap

from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1] / "docs"
INK, TEAL, LIGHT = "#142f45", "#00726c", "#e8f4f3"


def draw(pdf, number, section):
    fig = Figure(figsize=(8.5, 11))
    lines = section.strip().splitlines()

    def label(x, y, content, size=11, color=INK, bold=False, mono=False):
        fig.text(x/612, 1-y/792, content, fontsize=size, color=color, va="top",
                 weight="bold" if bold else "normal",
                 family="DejaVu Sans Mono" if mono else "DejaVu Sans")

    def band(top, height, color):
        fig.add_artist(Rectangle((46/612, 1-(top+height)/792), 520/612,
                                 height/792, color=color, linewidth=0))

    label(46, 32, "DISTMOB     /     NETWORK RESEARCH", 10, TEAL, True)
    label(466, 32, "ITERATION   01", 10, TEAL, True)
    band(52, 2, TEAL)
    label(46, 70, lines[0], 22, INK, True)
    y, row = 111, 0
    for line in lines[1:]:
        if not line or line.startswith("| ---"):
            continue
        if row and not line.startswith("| "):
            y += 10
            row = 0
        if line.startswith("## "):
            label(46, y+3, line[3:], 13, TEAL, True)
            y += 26
            row = 0
        elif line.startswith("| "):
            cells = line[2:].split(" | ")
            band(y, 23, INK if not row else LIGHT if row % 2 else "#f5f8fa")
            for i, cell in enumerate(cells):
                label(53+i*520/len(cells), y+5, cell, 9.5,
                      "white" if not row else INK, not row)
            row += 1
            y += 23
        elif line.startswith("    "):
            label(54, y, line[4:], 10.5, TEAL, mono=True)
            y += 17
        else:
            quote = line.startswith("> ")
            for part in textwrap.wrap(line[2:] if quote else line, 74 if quote else 85):
                label(46, y, part, 11.1, TEAL if quote else INK, quote)
                y += 16
        if not line.startswith(("| ", "    ", "## ")):
            y += 9
    if y > 744:
        raise ValueError((number, y))
    band(750, 1, TEAL)
    label(46, 760, "Wireless mobility    /    Simulation and evidence", 9, TEAL)
    label(533, 760, f"{number:02d}", 10, INK, True)
    pdf.savefig(fig)


if __name__ == "__main__":
    source = (ROOT / "handbook.md").read_text(encoding="utf-8")
    with PdfPages(ROOT / "DISTMOB-Handbook.pdf", metadata={"CreationDate": None}) as pdf:
        for page, section in enumerate(source[2:].split("\n# "), 1):
            draw(pdf, page, section)
