"""Generate the cumulative handbook. Tables and plot read the experiment outputs."""
import json
import textwrap
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure

from analysis import ROOT, grouped, summarize

HERE = Path(__file__).resolve().parent
INK, GREEN, RED = '#18334c', '#006e67', '#a23c23'


def page(pdf, source, number, chapter, report):
    fig = Figure(figsize=(8.5, 11))
    title, *body = source.strip().splitlines()

    def put(x, y, s, size=11, color=INK, bold=False, family='DejaVu Sans'):
        fig.text(x/612, 1-y/792, s, va='top', fontsize=size, color=color,
                 fontweight='bold' if bold else 'normal', fontfamily=family)

    put(42, 32, 'DISTMOB     /     WIRELESS MOBILITY', 10, GREEN, True)
    put(477, 32, f'STUDY    {chapter:02}', 10, GREEN, True)
    put(42, 64, title, 22, INK, True)
    put(42, 755, 'TU Ilmenau RCSE preparation     /     Independent simulation study', 9, GREEN)
    put(535, 755, f'{number:02}', 10, GREEN, True)
    y = 106
    header = True
    for line in body:
        if not line or line.startswith('| ---'):
            continue
        if line == '@curve':
            data = grouped('development.csv')
            ax = fig.add_axes([.155, 1-(y+234)/792, .72, .25])
            points = [(w, a[:, 1].mean()*100, a[:, 0].mean()*100)
                      for (name, w), a in data.items() if name == 'fixed']
            _, x, z = zip(*points)
            ax.plot(x, z, 'o-', color=GREEN)
            ax.axvline(2, color=RED, ls='--')
            for w, a, b in points:
                if w in (0, .1, 1.15):
                    ax.annotate(f'w = {w:g}', (a, b), xytext=(-38 if not w else 8, 9 if w != 1.15 else -6),
                                textcoords='offset points', color=INK)
            ax.set(xlabel='Switch rate (%)', ylabel='Outage (%)', ylim=(7, 35))
            ax.grid(alpha=.18)
            y += 292
        elif line == '@table':
            labels = ['Controller', 'Outage', 'Switch', 'P05', 'Served']
            for key, row in [('Controller', None), *report.items()]:
                if row:
                    m = row['mean']
                    labels = [key, f"{m['outage']:.2%}", f"{m['switch']:.2%}",
                              f"{m['p05']:.2f}", f"{m['served']:.2%}"]
                for x, label in zip([42, 215, 302, 395, 474], labels):
                    put(x, y, label, 10.5, GREEN if not row or key == 'fixed 0.1' else INK,
                        not row or key == 'fixed 0.1')
                y += 19
            y += 6
        elif line == '@interval':
            for name in ['fixed 1.15', 'flex 0.1']:
                lo, avg, hi = np.array(report[name]['chosen_minus_row_95pct']['outage'])*100
                put(42, y, f'Against {name}: {avg:+.2f} points   (95% interval {lo:+.2f} to {hi:+.2f})',
                    10.5, GREEN, True)
                y += 20
        elif line.startswith('| '):
            cells = line[2:].strip('|').split(' | ')
            for j, cell in enumerate(cells):
                put(42+526*j/len(cells), y, cell, 9.6, GREEN if header else INK, header)
            header = False
            y += 21
        elif line.startswith('## '):
            put(42, y, line[3:], 13, GREEN, True)
            y += 24
            header = True
        elif line.startswith('    '):
            put(47, y, line[4:], 10.4, GREEN, family='DejaVu Sans Mono')
            y += 18
        else:
            quote = line.startswith('> ')
            for part in textwrap.wrap(line.removeprefix('> '), 72 if quote else 85):
                put(42, y, part, 10.8, GREEN if quote else INK, quote)
                y += 15.6
            y += 9
    if y > 745:
        raise ValueError((title, y))
    pdf.savefig(fig)


if __name__ == '__main__':
    report = summarize()
    if report != json.loads((ROOT/'summary.json').read_text()):
        raise ValueError('Regenerate summary first')
    with PdfPages(HERE/'DISTMOB-Handbook.pdf', metadata={'CreationDate': None}) as pdf:
        n = 0
        for chapter, filename in enumerate(['history.md', 'chapter.md'], 1):
            for source in (HERE/filename).read_text(encoding='utf8')[2:].split('\n# '):
                n += 1
                page(pdf, source, n, chapter, report)
