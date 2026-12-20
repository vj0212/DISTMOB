"""Regenerate the four studies in one PDF without changing earlier studies."""
import json
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from evidence import analyze
from forecast import HERE, OUT, METHODS
from handbook import page, section_text, old_report, summarize, PRIOR

LABELS = ['Blind', 'Stale', 'Reactive', 'Markov', 'Neural']


def table(info, scene):
    lines = ['| Method | RMSE | MAE | Loss | Switch | Delay']
    for method, label in zip(METHODS, LABELS):
        r = info['means']['common/'+scene][method]
        lines.append(f"| {label} | {r['rmse']:.2f} | {r['mae']:.2f} | {r['loss']:.2%} | "
                     f"{r['switch']:.2%} | {r['mean_ms']:.1f}")
    return '\n'.join(lines)


def render(info):
    text = (HERE/'chapter.md').read_text(encoding='utf8')
    for scene in ['familiar','fast']:
        text = text.replace('@'+scene,table(info,scene))
    d = info['neural_minus_markov_pp']['common/familiar']
    primary = (f"Neural loss averaged {d['mean']:.3f} percentage points above Markov "
               f"(paired 95% interval {d['low']:+.3f} to {d['high']:+.3f} points). "
               "The interval includes zero. We have no clear evidence of a neural advantage. "
               "Reactive produced the lowest average packet loss despite higher RMSE.")
    times = json.loads((OUT/'timings.json').read_text())
    timing = (f"Median forecast times for 144 links were {times['reactive']['median_us']:.1f} "
              f"microseconds for Reactive, {times['markov']['median_us']:.1f} for Markov and "
              f"{times['neural']['median_us']:.1f} for Neural. Each used 1,000 warmed calls on "
              "this host. These timings exclude data collection, assignment and simulation.")
    return text.replace('@primary',primary).replace('@timing',timing)


def chart(pdf, info, number):
    fig = Figure(figsize=(8.5,11))
    ink, teal, orange = '#18334c', '#006e67', '#a23c23'
    fig.text(.07,.945,'DISTMOB     /     MODEL DIAGNOSTICS                                        STUDY    04',
             weight='bold', color=teal)
    fig.text(.07,.885,'Training error and packet loss',size=21,weight='bold',color=ink)
    ax = fig.add_axes([.16,.597,.73,.218])
    epoch, train, valid = np.loadtxt(OUT/'learning.csv',delimiter=',',skiprows=1).T
    ax.plot(epoch, train, label='Training',color=ink)
    ax.plot(epoch, valid, label='Validation',color=teal)
    idx = valid.argmin()
    ax.scatter(epoch[idx],valid[idx],color=orange,zorder=3)
    ax.annotate('Saved epoch 20',(epoch[idx],valid[idx]),xytext=(-48,47),
                textcoords='offset points',arrowprops={'arrowstyle':'->','color':orange},color=orange)
    ax.legend(frameon=False)
    ax.set(xlabel='Epoch',ylabel='RMSE (Mbps)')
    ax.grid(alpha=.15)
    fig.text(.08,.49,'Loss after the optimizer makes its choices',weight='bold',size=14,color=ink)
    ax = fig.add_axes([.21,.205,.69,.23])
    y = np.arange(5)
    for shift, scene, label, color in [(-.18,'familiar','Familiar',teal),(.18,'fast','Fast',orange)]:
        values = [100*info['means']['common/'+scene][m]['loss'] for m in METHODS]
        bars = ax.barh(y+shift,values,height=.34,color=color,label=label)
        ax.bar_label(bars,fmt='%.2f',padding=4,fontsize=9)
    ax.set_yticks(y,LABELS)
    ax.invert_yaxis()
    ax.set(xlabel='Dropped packets (%)',xlim=(0,21))
    ax.legend(loc='lower right',frameon=False,fontsize=9)
    fig.text(.08,.11,'Each bar averages journey loss fractions. Channel conditions differ between groups.\n'
             'Compare methods within each group. Forecast accuracy alone cannot select the controller.',
             color=ink,linespacing=1.6,fontsize=10)
    fig.text(.87,.04,str(number),weight='bold',color=ink)
    pdf.savefig(fig)


if __name__ == '__main__':
    info = analyze()
    if info != json.loads((OUT/'summary.json').read_text()):
        raise ValueError('Rebuild summary first')
    previous = HERE.parent/'iteration03'
    chapters = [(PRIOR/'history.md').read_text(), (PRIOR/'chapter.md').read_text(),
                section_text((previous/'chapter.md').read_text(),summarize()),render(info)]
    old = old_report()
    with PdfPages(HERE/'DISTMOB-Handbook.pdf',metadata={'CreationDate':None}) as pdf:
        n = 0
        for i, text in enumerate(chapters,1):
            for source in text[2:].split('\n# '):
                n += 1
                page(pdf,source,n,i,old)
        chart(pdf,info,n+1)
