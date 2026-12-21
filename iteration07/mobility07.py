"""Study 07. Compare local wave maps at similar handover rates."""
import csv
import json
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.stats import t

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
sys.path.insert(0,str(HERE.parent/'iteration06'))
from field import sources, reference, survey, complex_field, fit, plane_basis, ridge, initialize
from experiment import plans, measure, arrivals, motion, radio, gap

DEV, TEST = range(1001,1007), range(1101,1121)
METHODS = ('sine','pinn','plane','exact')
STARTS = (0,1,2)
COARSE = np.arange(33)/20


def estimators(seed):
    src = sources(seed)
    x,y = survey(seed,24,src)
    coef = ridge(x,y)
    yield 'plane',0,lambda p:plane_basis(p)@coef
    yield 'exact',0,lambda p:reference(p,src)
    for start in STARTS:
        for m in ('sine','pinn'):
            # Vary initialization only. Keep observations and collocation fixed.
            points = np.random.default_rng(seed+30000).uniform(-1,1,(128,2))
            params = fit(seed,x,y,float(m=='pinn'),setup=(initialize(seed+start*100000),points))
            yield m,start,lambda p,params=params:complex_field(p,params)


def world(seed):
    pos,demand = motion(seed)
    true = radio(reference(pos[1:].reshape(-1,2),sources(seed))).reshape(240,24,6)
    noisy = (pos[:-1]+np.random.default_rng(seed+90000).normal(0,.05,pos[:-1].shape)).clip(-1,1)
    return pos,demand,true,noisy


def estimates(seed,dev):
    pos,demand,true,noisy = world(seed)
    traffic = arrivals(demand[1:])
    output = []
    for m,start,fn in estimators(seed):
        for condition,xy in [('clean',pos[:-1]),('noisy',noisy)]:
            if dev and condition=='noisy':
                continue
            guess = radio(fn(xy.reshape(-1,2))).reshape(true.shape)
            missing = gap(guess,demand[:-1,:,None])
            output.append((m,start,condition,missing))
    return true,traffic,output


def switches(args):
    seed,grid,prepared = args
    rows = []
    for m,i,_,missing in prepared:
        for w in grid[m]:
            path = plans(missing,seed,w)
            rows.append((seed,m,i,float(w),np.mean(path[1:]!=path[:-1])))
    return rows


def choose(rows):
    if {r[0] for r in rows}!=set(DEV):
        raise ValueError('Development seeds only')
    chosen, fine = {}, {}
    for m in METHODS:
        grid = sorted({r[3] for r in rows if r[1]==m})
        scores = []
        for w in grid:
            items = [r for r in rows if r[1]==m and r[3]==w]
            starts = STARTS if m in ('sine','pinn') else [0]
            expected = {(s,i) for s in DEV for i in starts}
            if {(r[0],r[2]) for r in items}!=expected or len(items)!=len(expected):
                raise ValueError('Incomplete sweep')
            scores.append((np.mean([r[4] for r in items]),w))
        eligible = [(abs(rate-.019),w,rate) for rate,w in scores if rate<=.02]
        _,w,rate = min(eligible or [(v,w,v) for v,w in scores])
        chosen[m] = dict(weight=w,development_switch=rate,feasible=bool(eligible))
        fine[m] = []
        for (a,u),(b,v) in zip(scores,scores[1:]):
            if a>=.019>=b:
                fine[m] = np.round(np.linspace(u,v,11)[1:-1],5).tolist()
                break
    return chosen,fine


def confirm(args):
    seed,lock = args
    true,traffic,batch = estimates(seed,False)
    records = []
    for m,i,condition,missing in batch:
        settings = [(condition,lock[m]['weight'])]
        if condition=='clean':
            settings.append(('common',.55))
        for scenario,weight in settings:
            path = plans(missing,seed,weight)
            records.append([seed,m,i,scenario,weight,*measure(path,true,traffic)])
    return records


def summarize(rows,lock):
    d = {(int(r[0]),r[1],int(r[2]),r[3]):r for r in rows}
    expected = {(s,m,i,c) for s in TEST for m in METHODS
                for i in (STARTS if m in ('sine','pinn') else [0])
                for c in ('clean','common','noisy')}
    if set(d)!=expected or len(rows)!=len(d):
        raise ValueError('Unpaired confirmation')
    for (s,m,i,c),r in d.items():
        if float(r[4])!=(.55 if c=='common' else lock[m]['weight']):
            raise ValueError('Unlocked weight')
        if int(r[5])!=sum(map(int,r[6:9])) or int(r[5])!=int(d[s,'plane',0,'clean'][5]):
            raise ValueError('Invalid accounting')
    report = {}
    for c in ('clean','common','noisy'):
        means,losses = {},{}
        for m in METHODS:
            starts = STARTS if m in ('sine','pinn') else [0]
            data = np.array([[d[s,m,i,c][9:14] for i in starts] for s in TEST],float)
            losses[m] = data[:,:,0].mean(1)
            means[m] = dict(zip(['loss','switch','delay','p95','jitter'],data.mean((0,1))))
            means[m]['loss_per_start'] = data[:,:,0].mean(0).tolist()
        contrasts = {}
        for m in ('sine','plane'):
            delta = 100*(losses['pinn']-losses[m])
            hw = t.ppf(.975,len(delta)-1)*delta.std(ddof=1)/np.sqrt(len(delta))
            contrasts[m] = dict(mean=delta.mean(),low=delta.mean()-hw,high=delta.mean()+hw,
                                wins=int((delta<0).sum()))
        report[c] = dict(means=means,pinn_minus_pp=contrasts)
    return report


def save(name,header,rows):
    with (OUT/name).open('w',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)


def main():
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        prep = {s:estimates(s,True)[2] for s in DEV}
        def sweep(grid):
            return [r for group in pool.map(switches,[(s,grid,prep[s]) for s in DEV]) for r in group]
        dev = sweep({m:COARSE for m in METHODS})
        dev += sweep(choose(dev)[1])
        lock = choose(dev)[0]
        save('development.csv','seed method start weight switch',dev)
        (OUT/'lock.json').write_text(json.dumps(lock,indent=2)+'\n')
        print(lock,flush=True)
        rows = [r for batch in pool.map(confirm,[(s,lock) for s in TEST]) for r in batch]
        report = summarize(rows,lock)
        save('confirmation.csv','seed method start scenario weight offered delivered dropped pending loss switch mean_ms p95_ms jitter_ms',rows)
        (OUT/'summary.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
