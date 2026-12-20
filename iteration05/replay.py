"""Separated decision and evaluation paths. Only historical signals enter infer()."""
import csv
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.optimize import linear_sum_assignment

from learning import (OUT, H, DEV, TEST, RULES, METHODS, STARTS, infer, model,
                      design, observe, actual, targets)
from network import USERS, initial
from control import SLOTS
from packets import fifo, arrivals, delays
from study import schedule

GRID = np.arange(33)/20
BUDGET = .02
FAMILIAR = ('light','heavy')
CASES = (*FAMILIAR,'fast')
SCHEDULE = [(m,s) for m in METHODS for s in ((0,) if m in RULES else STARTS)]


def plans(missing, seed, weight):
    # Original normalized service cost is -1 + 1.8*gap. The constant cancels.
    slots = SLOTS[0]
    costs = 1.8*missing[:,:,slots]
    path = np.empty((len(missing)+1,24),dtype=int)
    path[0] = initial(seed)
    for t,table in enumerate(costs):
        penalty = 1.25*weight*(path[t,:,None] != slots)
        _, chosen = linear_sum_assignment(table + penalty)
        path[t+1] = slots[chosen]
    return path


def measure(path, truth, traffic):
    moved = path[1:] != path[:-1]
    rates = np.take_along_axis(truth,path[1:,:,None],axis=2)[...,0]/4
    accepted,sent,dropped,pending = fifo(traffic,schedule(rates,moved,20))
    mean,p95,jitter = delays(accepted,sent)
    return [traffic.sum(),sent.sum(),dropped.sum(),pending.sum(),
            dropped.sum()/traffic.sum(),moved.mean(),mean,p95,jitter]


def journey_job(job):
    seed, scene, lock = job
    obs, demand = observe(seed,scene)
    transition = json.loads((OUT/'transition.json').read_text())
    history = obs[:-1]
    features = design(history,demand[:-1],transition)
    truth = actual(obs[H:])
    target = targets(truth,features[-1])
    traffic = arrivals(demand[H:])
    records, bins = [], []
    for method,start in SCHEDULE:
        params = None if method in RULES else model(method,start)
        missing, prob = infer(method,features,history,params)
        if lock is None:
            switches = []
            for w in GRID:
                path = plans(missing,seed,w)
                switches.append(int((path[1:] != path[:-1]).sum()))
            records.append([seed,scene,method,start,*switches])
            continue
        brier = ((prob-target[...,2])**2).mean()
        gap_mae = abs(missing-target[...,1]).mean()
        # Calibration includes all candidate links, not only the chosen links.
        band = np.minimum((prob.ravel()*10).astype(int),9)
        bins.append([method,scene,np.bincount(band,minlength=10),
                     np.bincount(band,weights=prob.ravel(),minlength=10),
                     np.bincount(band,weights=target[...,2].ravel(),minlength=10)])
        for label,w in [('budget',lock[method]),('common',.60)]:
            values = measure(plans(missing,seed,w),truth,traffic)
            records.append([seed,scene,method,start,label,w,brier,gap_mae,*values])
    return records,bins


def select(rows):
    expected = {(s,c,m,i) for s in DEV for c in FAMILIAR for m,i in SCHEDULE}
    if len(rows)!=len(expected) or {tuple(r[:4]) for r in rows}!=expected:
        raise ValueError('Expected development grid only')
    lock, audit = {}, []
    for m in METHODS:
        rates = np.mean([r[4:] for r in rows if r[2]==m],axis=0)/((240-H)*24)
        valid = np.flatnonzero(rates <= BUDGET)
        j = valid[np.argmax(rates[valid])] if len(valid) else np.argmin(rates)
        lock[m] = float(GRID[j])
        audit.append([m,GRID[j],rates[j],int(bool(len(valid)))])
    return lock,audit


def save(name,header,rows):
    with (OUT/name).open('w',newline='') as stream:
        writer = csv.writer(stream,lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)


def main():
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = [(s,c,None) for s in DEV for c in FAMILIAR]
        dev = [r for rows,_ in pool.map(journey_job,jobs) for r in rows]
        lock,audit = select(dev)
        save('development.csv','seed scene method start '+' '.join(map(str,GRID)),dev)
        save('selection.csv','method weight switch feasible',audit)
        (OUT/'lock.json').write_text(json.dumps(lock,indent=2)+'\n')
        print(audit,flush=True)
        calibration = []
        for scene in CASES:
            batches = list(pool.map(journey_job,[(s,scene,lock) for s in TEST]))
            rows = [r for records,_ in batches for r in records]
            header = ('seed scene method start setting weight brier gap_mae offered delivered '
                      'dropped pending loss switch mean_ms p95_ms jitter_ms')
            save(scene+'.csv',header,rows)
            for method in METHODS:
                obs = [b[2:] for _,bins in batches for b in bins if b[0]==method]
                counts,forecasts,events = np.sum(obs,axis=0)
                for i,n in enumerate(counts):
                    if n:
                        calibration.append([scene,method,i,int(n),forecasts[i]/n,events[i]/n])
            print(scene,flush=True)
        save('calibration.csv','scene method bin n forecast observed',calibration)


if __name__ == '__main__':
    main()
