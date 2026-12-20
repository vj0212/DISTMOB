"""Finer development matching on four rules, confirmed on new seeds."""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np

from learning import (OUT, H, DEV, TEST, RULES, STARTS, infer, model, observe,
                      design, actual)
from replay import GRID, FAMILIAR, plans, measure, arrivals, save
from audit import development, interval

NAMES = ('reactive','two_gap','direct_gap','residual_gap')
FRESH = range(701,721)
TARGET = .019


def grids(rows):
    out = {}
    for m in NAMES:
        rate = np.mean([r[4:] for r in rows if r[2]==m],axis=0)/(232*24)
        j = next(j for j in range(1,len(rate)) if rate[j] <= TARGET < rate[j-1])
        middle = GRID[j-1]+.05*(rate[j-1]-TARGET)/(rate[j-1]-rate[j])
        out[m] = np.round(middle+.0025*np.arange(-4,5),6)
    return out


def run(job):
    seed,scene,choices = job
    obs,d = observe(seed,scene)
    features = design(obs[:-1],d[:-1],json.loads((OUT/'transition.json').read_text()))
    traffic = arrivals(d[H:])
    truth = actual(obs[H:])
    rows = []
    for name in NAMES:
        for start in ((0,) if name in RULES else STARTS):
            params = None if name in RULES else model(name,start)
            gap,_ = infer(name,features,obs[:-1],params)
            for weight in choices[name]:
                path = plans(gap,seed,weight)
                data = ([np.mean(path[1:]!=path[:-1])] if seed in DEV
                        else measure(path,truth,traffic))
                rows.append([seed,scene,name,start,weight,*data])
    return rows


def choose(rows,options):
    if set(r[0] for r in rows)!=set(DEV):
        raise ValueError('Use development journeys only')
    lock = {}
    for m in NAMES:
        rates = [(np.mean([r[-1] for r in rows if r[2]==m and r[4]==w]),w) for w in options[m]]
        lock[m] = [min((abs(rate-TARGET),w) for rate,w in rates if rate<=.02)[1]]
    return lock


def summarize_fresh(rows):
    expected = {(s,c,m,i) for s in FRESH for c in FAMILIAR for m in NAMES
                for i in ((0,) if m in RULES else STARTS)}
    if len(rows)!=len(expected) or set(tuple(r[:4]) for r in rows)!=expected:
        raise ValueError('Incomplete follow-up')
    means = {}
    for m in NAMES:
        means[m] = np.array([np.mean([r[9:12] for r in rows if r[0]==s and r[2]==m],axis=0)
                             for s in FRESH])
    return {m:dict(loss=a[:,0].mean(),switch=a[:,1].mean(),delay=a[:,2].mean(),
                   loss_minus_two_gap_pp=interval(100*(a[:,0]-means['two_gap'][:,0])),
                   loss_minus_direct_gap_pp=interval(100*(a[:,0]-means['direct_gap'][:,0])))
            for m,a in means.items()}


if __name__ == '__main__':
    if set(TEST)&set(FRESH):
        raise ValueError('Reused seeds')
    options = grids(development())
    with ProcessPoolExecutor(max_workers=4) as pool:
        def collect(seeds,settings):
            jobs = [(s,c,settings) for s in seeds for c in FAMILIAR]
            return [row for batch in pool.map(run,jobs) for row in batch]
        dev = collect(DEV,options)
        save('fine_grid.csv','seed scene method start weight switch',dev)
        lock = choose(dev,options)
        (OUT/'fine_lock.json').write_text(json.dumps(lock,indent=2)+'\n')
        fresh = collect(FRESH,lock)
        save('fresh.csv','seed scene method start weight offered delivered dropped pending loss switch mean_ms p95_ms jitter_ms',fresh)
        (OUT/'fresh.json').write_text(json.dumps(summarize_fresh(fresh),indent=2)+'\n')
