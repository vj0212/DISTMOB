"""Extend the prior renderer without changing either historical study."""
import json
import sys
from pathlib import Path
from matplotlib.backends.backend_pdf import PdfPages

from report import summarize
from study import ROOT, METHODS

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / 'iteration02'
sys.path.insert(0, str(PRIOR))
from book import page, summarize as old_report


def section_text(source, info):
    def result(m, ms=20, reuse=0):
        return info['means'][f'{m}/{ms}/{reuse}']

    outcomes = ['| Controller | Loss | Mean | P95 | Jitter | Switch']
    stress = ['| Controller | 0 ms | 20 ms | 50 ms | Reuse']
    for m in METHODS:
        r = result(m)
        outcomes.append(f"| {m} | {r['loss']:.2%} | {r['mean_ms']:.1f} | {r['p95_ms']:.1f} | "
                        f"{r['jitter_ms']:.2f} | {r['switch']:.2%}")
        values = [result(m, pause)['loss'] for pause in (0,20,50)] + [result(m,20,1)['loss']]
        stress.append('| '+m+' | '+' | '.join(f'{x:.2%}' for x in values))
    lo, delta, hi = info['loss_difference_pp']
    paired = (f"Fixed 0.10 lost fewer packets than fixed 1.15 on {info['lower_loss_count']} of 20 "
              f"journeys. The average reduction was {-delta:.2f} percentage points "
              f"(paired 95% interval {-hi:.2f} to {-lo:.2f} points).")
    return source.replace('@outcomes', '\n'.join(outcomes)).replace(
        '@sensitivity', '\n'.join(stress)).replace('@paired', paired)


if __name__ == '__main__':
    stats = summarize()
    if stats != json.loads((ROOT/'summary.json').read_text()):
        raise ValueError('Run report.py first')
    prior = old_report()
    with PdfPages(HERE/'DISTMOB-Handbook.pdf', metadata={'CreationDate': None}) as pdf:
        n = 0
        for chapter, path in enumerate([PRIOR/'history.md', PRIOR/'chapter.md', HERE/'chapter.md'], 1):
            text = path.read_text(encoding='utf8')
            if chapter == 3:
                text = section_text(text, stats)
            for source in text[2:].split('\n# '):
                n += 1
                page(pdf, source, n, chapter, prior)
