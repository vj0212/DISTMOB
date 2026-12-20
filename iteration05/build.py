"""Render the historical chapters and the evidence for Study 05."""
import json
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_pdf import PdfPages

from learning import HERE, OUT, METHODS
from audit import read, summarize as study05
from make_book import (page, old_report, PRIOR, section_text, summarize, render,
                       analyze, chart)

NAMES = dict(zip(METHODS, ['Reactive','Two-rate','Two-gap','Direct rate','Resid. rate',
                           'Direct gap','Resid. gap']))


def chapter(stats, fresh):
    text = (HERE/'chapter.md').read_text(encoding='utf8')
    table = ['| Method | Loss | Switch | Brier | Loss at 0.60']
    for m,r in stats['means']['budget/familiar'].items():
        common = stats['means']['common/familiar'][m]['loss']
        table.append(f"| {NAMES[m]} | {r['loss']:.2%} | {r['switch']:.2%} | {r['brier']:.4f} | {common:.2%}")
    short = ['| Method | Loss | Switch | Mean delay']
    for m,r in fresh.items():
        short.append(f"| {NAMES[m]} | {r['loss']:.3%} | {r['switch']:.3%} | {r['delay']:.1f} ms")
    d = stats['differences_pp']['budget/familiar']['residual_gap minus direct_gap']
    primary = (f"Residual gap lost {d['mean']:.3f} percentage points more than direct gap "
               f"(paired 95% interval {d['low']:.3f} to {d['high']:.3f}). This compares "
               "complete policies, including their selected switching costs.")
    f = fresh['direct_gap']['loss_minus_two_gap_pp']
    finding = (f"Direct gap reduced mean packet loss by {-f['mean']:.3f} percentage points "
               f"against two-gap (paired 95% interval {-f['high']:.3f} to {-f['low']:.3f}). "
               f"It recorded less loss on {f['negative']} of 20 journeys. These exploratory "
               "intervals have no adjustment for trying multiple comparisons.")
    return text.replace('@main','\n'.join(table)).replace('@delta',primary).replace(
        '@fresh','\n'.join(short)).replace('@finding',finding)


def figures(pdf,info,number):
    ink, green, rust = '#18334c', '#006e67', '#a23c23'
    fig = Figure(figsize=(8.5,11))
    fig.text(.07,.95,'DISTMOB     /     STUDY 05                                           RELIABILITY',
             weight='bold',color=green)
    fig.text(.07,.89,'Can we trust a risk estimate?',weight='bold',color=ink,size=21)
    rows = read('calibration.csv')
    for j,c in enumerate(['heavy','fast']):
        ax = fig.add_axes([.12+.45*j,.59,.34,.235])
        ax.plot([0,1],[0,1],ls='--',color='#94a6ae')
        for m,color in [('two_gap',ink),('direct_gap',green),('residual_gap',rust)]:
            pts = [(float(r['forecast']),float(r['observed'])) for r in rows
                   if r['method']==m and r['scene']==c]
            x,y = zip(*pts)
            ax.plot(x,y,'o-',color=color,markersize=4,label=NAMES[m])
        ax.set(xlim=(-.04,1.04),ylim=(-.04,1.04),xlabel='Predicted probability')
        ax.set_title('Heavy activity' if not j else 'Fast activity',color=ink,weight='bold')
        if not j:
            ax.set_ylabel('Observed frequency')
            ax.legend(fontsize=8,frameon=False)
        ax.grid(alpha=.15)
    fig.text(.08,.49,'Points on the dashed diagonal are well calibrated. A point above it means failures\n'
             'occur more often than forecast. Each point is a nonempty probability band. The\n'
             'two-state rule produces only a few distinct probabilities. Lines connect band means.',
             size=10.6,color=ink,linespacing=1.5)
    fig.text(.08,.368,'The initial comparison across training starts',size=14,weight='bold',color=ink)
    ax = fig.add_axes([.25,.151,.65,.18])
    models = list(METHODS[3:])
    for j,seed in enumerate([7,42,91]):
        ax.scatter([100*info['loss_by_start'][m][j] for m in models],np.arange(4),
                   color=[green,rust,ink][j],label=str(seed),s=40)
    ax.set_yticks(np.arange(4),[NAMES[m] for m in models])
    ax.invert_yaxis()
    ax.set_xlabel('Mean packet loss on familiar journeys (%)')
    ax.grid(axis='x',alpha=.2)
    ax.legend(ncols=3,fontsize=8,loc='upper left',frameon=False)
    fig.text(.08,.055,'Each point is a complete policy. Restarts share the same journeys.',color=ink,size=10)
    fig.text(.88,.055,str(number),color=ink,weight='bold')
    pdf.savefig(fig)


if __name__ == '__main__':
    stats = study05()
    if stats != json.loads((OUT/'summary.json').read_text()):
        raise ValueError('Rebuild summary')
    older = HERE.parent/'iteration03'
    four = analyze()
    sources = [(PRIOR/'history.md').read_text(),(PRIOR/'chapter.md').read_text(),
               section_text((older/'chapter.md').read_text(),summarize()),render(four),
               chapter(stats,json.loads((OUT/'fresh.json').read_text()))]
    prev = old_report()
    with PdfPages(HERE/'DISTMOB-Handbook.pdf', metadata={'CreationDate':None}) as pdf:
        n = 0
        for i,text in enumerate(sources,1):
            for block in text[2:].split('\n# '):
                n += 1
                page(pdf,block,n,i,prev)
            if i == 4:
                n += 1
                chart(pdf,four,n)
        figures(pdf,stats,n+1)
