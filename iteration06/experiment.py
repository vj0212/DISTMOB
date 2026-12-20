"""A sparse radio survey drives assignments and the historical packet simulator."""
import csv
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.spatial import cKDTree

from field import sources,reference,survey,fit,complex_field,plane_basis,ridge

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
sys.path.insert(0,str(HERE.parent/'iteration05'))
from replay import plans, measure, arrivals
from network import full_rate
from learning import gap

SEEDS = range(801,821)
CASES = ('sparse','dense','elevated','noisy','stale')
AXIS = np.linspace(-1,1,41)
GRID = np.stack(np.meshgrid(AXIS,AXIS),axis=-1).reshape(-1,2)


def motion(seed):
    rng = np.random.default_rng(seed+40000)
    initial = rng.uniform(0,2,(24,2))
    direction = rng.uniform(0,2*np.pi,24)
    v = np.column_stack([np.cos(direction),np.sin(direction)])*rng.uniform(.015,.055,(24,1))
    time = np.arange(241)[:,None,None]
    pos = 1-abs((initial+time*v)%4-2)
    demand = rng.uniform(1.8,5,(1,24))+.7*np.sin(time[:,:,0]*.06+np.arange(24)*.31)
    return pos,demand


def radio(u):
    return full_rate(10*np.log10(1e-12+10*np.abs(u)**2))


def build_maps(seed,x,y,wrong=False):
    nearest = cKDTree(x)
    coef = ridge(x,y)
    vanilla = fit(seed,x,y,0.)
    pinn = fit(seed,x,y)
    methods = dict(nearest=lambda p:y[nearest.query(p)[1]],
                   sine=lambda p:complex_field(p,vanilla),
                   pinn=lambda p:complex_field(p,pinn),
                   plane=lambda p:plane_basis(p)@coef)
    if wrong:
        off = fit(seed,x,y,ratio=1.15)
        methods['wrong_k'] = lambda p:complex_field(p,off)
    return methods,pinn


def run(seed):
    src = sources(seed)
    pos,demand = motion(seed)
    traffic = arrivals(demand[1:])
    rows = []
    for case in CASES:
        if case=='stale':
            methods = sparse
        else:
            x,y = survey(seed,64 if case=='dense' else 24,src,case=='elevated',
                         .20 if case=='noisy' else .05)
            methods,params = build_maps(seed,x,y,case=='sparse')
            if case=='sparse':
                sparse = {k:v for k,v in methods.items() if k!='wrong_k'}
                if seed==801:
                    np.savez(OUT/'example.npz',positions=x,values=y,omega=params[0],
                             bias=params[1],weights=params[2],plane=(plane_basis(GRID)@ridge(x,y))[:,0],
                             sine=methods['sine'](GRID)[:,0])
        elevated = case=='elevated'
        truth = reference(GRID,src,elevated)
        service = radio(reference(pos[1:].reshape(-1,2),src,elevated)).reshape(240,24,6)
        loc = pos[np.maximum(0,np.arange(240)-int(case=='stale'))].reshape(-1,2)
        for name,fn in {**methods,'exact':lambda p:reference(p,src,elevated)}.items():
            pred = fn(GRID)
            nmse = np.sum(abs(pred-truth)**2)/np.sum(abs(truth)**2)
            rmse = np.mean((radio(pred)-radio(truth))**2)**.5
            guess = radio(fn(loc)).reshape(240,24,6)
            missing = gap(guess,demand[:-1,:,None])
            path = plans(missing,seed,.55)
            values = measure(path,service,traffic)
            rows.append([seed,case,name,nmse,rmse,*values])
    return rows


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = [r for batch in pool.map(run,SEEDS) for r in batch]
    with (OUT/'maps.csv').open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow('seed case method nmse rmse offered delivered dropped pending loss switch mean_ms p95_ms jitter_ms'.split())
        writer.writerows(rows)
