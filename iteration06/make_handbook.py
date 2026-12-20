"""Rebuild earlier study pages from their sources and append Study 06."""
import json
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from field import complex_field, reference, sources
from experiment import HERE,OUT,GRID,AXIS,radio
from analysis06 import summary,queue_check
from volume_summary import report
import build as old


def blocks():
    info = summary()
    data = (HERE/'chapter.md').read_text()
    names = {'nearest':'Nearest','sine':'Sine','pinn':'PINN','plane':'Plane',
             'wrong_k':'Wrong k','exact':'Exact'}
    lines = ['| Map | NMSE | Loss | Switch | Delay (ms)']
    for name,label in names.items():
        r = info['sparse']['means'][name]
        lines.append(f"| {label} | {r['nmse']:.3f} | {r['loss']:.2%} | {r['switch']:.2%} | {r['mean_ms']:.1f}")
    data = data.replace('@primary','\n'.join(lines))
    lines = ['| Case | Sine | PINN | Plane | Exact']
    for case,r in info.items():
        lines.append('| '+case.title()+' | '+' | '.join(f"{r['means'][m]['loss']:.2%}" for m in
                                                       ['sine','pinn','plane','exact']))
    data = data.replace('@stress','\n'.join(lines))
    lines = ['| Model | Probes | NMSE | Loss | Switch']
    for label,r in zip(['2D PINN | 32','2D PINN | 96','3D sine | 96','3D PINN | 96','3D plane | 96'],
                       report()['means'].values()):
        lines.append(f"| {label} | {r['nmse']:.3f} | {r['loss']:.2%} | {r['switch']:.2%}")
    data = data.replace('@volume','\n'.join(lines))
    lines = ['| Rate | Delivered | Dropped | Pending | ns-3 | DISTMOB']
    for r in queue_check():
        lines.append(f"| {r['bps']/1e6:.4f} | {r['delivered']} | {r['dropped']} | {r['pending']} | "
                     f"{r['ns_delay']:.2f} | {r['delay']:.2f}")
    return data.replace('@queue','\n'.join(lines))


def plot(pdf,n):
    fig = Figure(figsize=(8.5,11))
    ink,green = '#18334c','#006e67'
    fig.text(.07,.95,'DISTMOB     /     STUDY 06                                          SPATIAL MAPS',
             weight='bold',color=green)
    fig.text(.07,.89,'The same 24 measurements',size=21,weight='bold',color=ink)
    fig.text(.07,.827,'Each square is two wavelengths wide. Dots mark survey locations.\n'
             'Colour shows available full-slot Mbps for AP 1 in environment 801.',color=ink,linespacing=1.5)
    with np.load(OUT/'example.npz') as d:
        fitted = complex_field(GRID,[d['omega'],d['bias'],d['weights']])[:,0]
        fields = [reference(GRID,sources(801))[:,0],d['sine'],fitted,d['plane']]
        for j,(u,title) in enumerate(zip(fields,['Generated reference','Data-only network',
                                               'Helmholtz PINN','Classical plane waves'])):
            ax = fig.add_axes([.11+.42*(j%2),.505-.295*(j//2),.34,.247])
            im = ax.imshow(radio(u).reshape(len(AXIS),-1),origin='lower',extent=[-1,1,-1,1],
                           vmin=0,vmax=24,interpolation='nearest',cmap='viridis')
            ax.scatter(*d['positions'].T,s=11,c='white',edgecolors=ink,linewidths=.55)
            ax.set_title(title,size=11,color=ink,weight='bold')
            ax.set_xticks([])
            ax.set_yticks([])
    fig.colorbar(im,cax=fig.add_axes([.18,.158,.64,.014]),orientation='horizontal',ticks=[0,6,12,18,24])
    fig.text(.09,.07,'Dark areas have low service. This example illustrates one environment.\n'
             'Study conclusions use paired results from all 20 primary environments.',color=ink,linespacing=1.45)
    fig.text(.89,.05,str(n),weight='bold',color=ink)
    pdf.savefig(fig)


if __name__=='__main__':
    data = old.study05()
    earlier = HERE.parent/'iteration03'
    four = old.analyze()
    chapters = [(old.PRIOR/'history.md').read_text(), (old.PRIOR/'chapter.md').read_text(),
                old.section_text((earlier/'chapter.md').read_text(),old.summarize()),old.render(four),
                old.chapter(data,json.loads((old.OUT/'fresh.json').read_text())),blocks()]
    prev = old.old_report()
    with PdfPages(HERE/'DISTMOB-Handbook.pdf',metadata={'CreationDate':None}) as pdf:
        n = 0
        for i,text in enumerate(chapters,1):
            for block in text[2:].split('\n# '):
                n += 1
                old.page(pdf,block,n,i,prev)
            if i == 4:
                n += 1
                old.chart(pdf,four,n)
            if i == 5:
                n += 1
                old.figures(pdf,data,n)
        plot(pdf,n+1)
