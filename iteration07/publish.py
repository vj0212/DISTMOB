"""Build the short research report, full handbook and README figure."""
import textwrap
from mobility07 import HERE, OUT
from make_handbook import old, blocks, plot, json, PdfPages, Figure, np
from export import SEED, estimators, sources, survey, GRID, radio

ink,accent,muted = '#123243','#007c73','#486071'
stats = json.loads((OUT/'summary.json').read_text())
bench = json.loads((OUT/'portable.json').read_text())


def maps(fig, y, height):
    probes,_ = survey(SEED,24,sources(SEED))
    fits = {m:f for m,i,f in estimators(SEED) if i==0}
    for j,(key,label) in enumerate([('sine','Data only'),('pinn','Helmholtz PINN'),('exact','Reference')]):
        ax = fig.add_axes([.075+.293*j,y,.267,height])
        val = radio(fits[key](GRID))[:,0].reshape(41,41)
        ax.imshow(val,origin='lower',extent=(-1.025,1.025,-1.025,1.025),vmin=0,vmax=24,cmap='viridis')
        ax.scatter(*probes.T,s=10,c='white',edgecolors=ink,linewidths=.65)
        ax.set_title(label,color=ink,size=11,weight='bold')
        ax.axis('off')
    fig.text(.075,y-.032,'AP 1   /   24 white survey points     •     Dark purple  0      →      Yellow  24 Mbps',size=9,color=muted)


def page(pdf,n,title,subtitle,sections,graphic=None):
    fig = Figure(figsize=(8.27,11.69))
    def label(x,y,s,size=11,c=ink,bold=False):
        fig.text(x,y,s,fontsize=size,color=c,weight='bold' if bold else 'normal')
    label(.075,.946,'DISTMOB    /    RADIO LAB                                       STUDY 07     •     SIMULATION',10,accent,True)
    label(.075,.88,title,22,ink,True)
    label(.075,.84,subtitle,11,muted)
    y = .78
    if graphic=='maps':
        maps(fig,.574,.191)
        y = .485
    if graphic=='results':
        label(.075,.779,'Clean positions     /     Mean of 20 held-out environments',12,accent,True)
        for x,s in zip([.075,.43,.59,.76],['Map','Loss','Switches','Delay']):
            label(x,.735,s,10,muted,True)
        for j,(k,name) in enumerate([('sine','Data only'),('pinn','Helmholtz PINN'),('plane','Plane waves'),('exact','Reference')]):
            r = stats['clean']['means'][k]
            cells = [name,f"{100*r['loss']:.3f}%",f"{100*r['switch']:.3f}%",f"{r['delay']:.1f} ms"]
            for x,s in zip([.075,.43,.59,.76],cells):
                label(x,.698-.037*j,s,11,accent if j==1 else ink,j==1)
        y = .525
    for heading,body in sections:
        label(.075,y,heading,13,accent,True)
        y -= .032
        for line in textwrap.wrap(body,83,break_long_words=False):
            label(.075,y,line,10.8)
            y -= .019
        y -= .020
    if y<.055:
        raise ValueError((title,y))
    label(.075,.043,'VIKRAM KUMAR      /      COMMUNICATIONS   +   NEURAL NETWORKS',9,muted,True)
    label(.89,.043,str(n),10,ink,True)
    pdf.savefig(fig)


def add(pdf,n):
    page(pdf,n,'Can a receiver see a fade coming?', 'A robot crosses a floor. Its radio link weakens just as it needs to send data.',[
        ('Why does the signal dip?', 'Copies of a wave can meet out of step and cancel. The dark patches above show where one transmitter offers little capacity. The simulator knows the whole field. The two networks see the same 24 noisy samples of strength and phase. Only the middle one also learns from the wave equation.'),
        ('Watch a queue fill', 'Open DISTMOB.html and keep Receiver 01 and Helmholtz PINN selected. Click Next loss. At 3.1 seconds the waiting line runs out of space. Scrub back to see demand overtake capacity. A brief dip can pass without losing a packet. A long one can fill all 64 places.'),
        ('Change the map', 'Select Data-only network at the same time. The route and traffic stay fixed. The chosen access point and earlier backlog can change. Next switch shows the cost of reconnecting. This is one recorded simulation, seed 1101 and training start zero. The next page covers all test environments.')],'maps')
    page(pdf,n+1,'What did the wave equation buy?', 'Loss counts packets dropped at a full buffer. Switching counts changes per device-step.',[
        ('About 14 fewer lost packets per 1,000 offered', 'With separately tuned controllers, the PINN beat its data-only twin in all 20 environments. Mean loss fell by 1.438 percentage points. The paired 95% interval for the reduction is 1.167 to 1.710 points. This compares whole policies, including their switching costs.'),
        ('The simpler physical model is competitive', 'Plane waves gave lower mean loss. PINN minus plane waves was +0.149 points. The exploratory interval spans zero (−0.013 to +0.311). Both models exploit wave structure. These results do not establish a neural advantage.'),
        ('The switching target slipped', 'The PINN switched on 2.093% of decisions, above the 2% development target. The data-only model stayed just under it. At a common cost of 0.55 the PINN still reduced loss (1.120% versus 2.717%) and switched less often (3.113% versus 3.664%). Neither policy met the target there.')],'results')
    page(pdf,n+2,'From a wave to a packet', 'The communication model and the learning objective meet at the predicted link rate.',[
        ('01    Sample a small region', 'Coordinates span −1 to +1 wavelengths on each axis. Each of six channels sums five exterior cylindrical sources. At each survey point add independent Gaussian noise with standard deviation 0.05 to each real and imaginary component. The phase reference is assumed stable.'),
        ('02    Learn a continuous field', 'A network maps two coordinates through 96 sine units to 12 outputs, real and imaginary parts for six fields. Both twins minimize mean squared survey error using Adam for 600 steps. The PINN adds the mean squared residual (Δu + k²u) / k² at 128 unlabelled points, with k = 2π. For sin(k x·w + b), this residual is the activation times (1 − ||w||²). Exact derivatives keep training small.'),
        ('03    Supply an independent physics baseline', 'Ridge regression fits 64 fixed plane-wave directions with penalty 0.01. The reference uses the true field at the reported position. Neither has access to the next position. The learned estimators are refitted in each environment.'),
        ('04    Allocate scarce airtime', 'The full rate is min(24, 8 log₂(1 + 10 |u|²)) Mbps. Four equal slots share each access point. Every 100 ms, linear assignment minimizes total cost across 24 receivers. Each cost is 1.8 times the unmet demand fraction plus 1.25 times a tuned weight for changing access point.'),
        ('05    Evaluate on the next actual position', 'A switch pauses service for 20 ms. The simulator tracks packets in arrival order at 10 ms resolution. Offered packets equal delivered plus dropped plus those still pending. Delay concerns delivered packets. Loss alone misses waiting time and the final backlog.')])
    page(pdf,n+3,'What the evidence supports', 'A reproducible software experiment with a separate inference benchmark.',[
        ('Lock the controller before evaluation', 'Seeds 1001–1006 tune each switch penalty toward 1.9% under a 2% mean ceiling. Search 0 to 1.6 in steps of 0.05, then refine the crossing in steps of 0.005. Freeze costs before seeds 1101–1120. Three matched initializations per neural model share each environment. Average starts first, then use a paired t interval with 19 degrees of freedom.'),
        ('Read stress tests carefully', 'Add independent position errors of 0.05 wavelengths per axis and clip to the square. PINN loss becomes 1.948%, with switching up to 2.509%. More frequent switching changes the service trade-off. A lower loss here cannot establish that noisy coordinates help. The spread display measures sensitivity to initialization and has no probability calibration.'),
        ('What fits in a small runtime?', f"The C++17 example uses a separate fixed Study 06 map, seed 801. Its float parameters occupy {bench['weights_bytes']:,} bytes. Across {bench['grid_links']:,} grid links the largest rate difference from Python was {bench['max_error_mbps']:.6f} Mbps. On {bench['machine']}, 24 positions × six links took {bench['median_us']:.1f} microseconds at the median and {bench['p95_us']:.1f} at the 95th percentile. This includes the call boundary and excludes fitting, assignment and packet handling."),
        ('Where the model can break', 'The 3D view shows height as capacity. The simulated field lives in two dimensions. Study 06 found that elevated sources can invalidate this equation. Real evaluation needs calibrated phase and position, held-out spatial measurements and separate network trials. A controller with a strict switch budget also needs an explicit constraint.'),
        ('Reproduction trail', 'Start with iteration07/README.md, protocol.md and results/confirmation.csv. The handbook covers the earlier counterexamples and packet checks. The offline replay uses rounded displays and exact event counts.')])

if __name__=='__main__':
    hero = Figure(figsize=(9,3.55))
    maps(hero,.14,.71)
    hero.savefig(HERE/'field-comparison.png',dpi=138)
    with PdfPages(HERE/'DISTMOB-Brief.pdf',metadata={'CreationDate':None}) as pdf:
        add(pdf,1)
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
        add(pdf,n+2)
