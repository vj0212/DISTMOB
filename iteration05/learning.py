"""Study 05. Two-target regression with or without a fixed radio offset."""
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
sys.path.insert(0, str(HERE.parent/'iteration04'))
from forecast import H, observe, actual, links, windows, forward, gradients

TRAIN, VALID = range(501,517), range(521,525)
DEV, TEST = range(531,537), range(601,621)
STARTS = (7,42,91)
MODELS = ('direct_rate','residual_rate','direct_gap','residual_gap')
RULES = ('reactive','two_rate','two_gap')
METHODS = RULES + MODELS


def training_scene(seed):
    return 'light' if seed % 2 else 'heavy'


def transitions():
    counts = np.zeros((2,2), dtype=int)
    for seed in TRAIN:
        # One transmitter flag per AP, not 24 copies of the same flag.
        states = observe(seed,training_scene(seed))[0][:,0,:,2].astype(int)
        np.add.at(counts, (states[:-1], states[1:]), 1)
    return (counts[:,1]/counts.sum(1)).tolist()


def gap(rate, demand):
    return np.maximum(0., 1-rate/(4*demand))


def mixture(quiet, busy, prob, need):
    g0, g1 = gap(quiet,need), gap(busy,need)
    return np.stack([((1-prob)*quiet+prob*busy)/24,
                     (1-prob)*g0+prob*g1,
                     (1-prob)*(g0>0)+prob*(g1>0)], axis=-1).clip(0,1)


def design(obs, demand, transition):
    now = obs[H-1:]
    need = demand[H-1:,:,None]
    quiet, busy = links(now)
    prob = np.asarray(transition)[now[...,2].astype(int)]
    base = mixture(quiet,busy,prob,need)
    current = np.broadcast_to(need, quiet.shape).reshape(-1,1)
    x = np.column_stack([windows(obs), (current-4)/3, 2*base.reshape(-1,3)-1])
    return x, base, need


def targets(truth, need):
    # Both probability and severity refer to the same event at current demand.
    missing = gap(truth,need)
    return np.stack([truth/24, missing, missing>0],axis=-1)


def sample(seeds, transition):
    batches = []
    for seed in seeds:
        obs, demand = observe(seed, training_scene(seed))
        x, b, need = design(obs[:-1],demand[:-1],transition)
        y = targets(actual(obs[H:]),need)
        ix = np.random.default_rng(seed).choice(len(x),4096,replace=False)
        batches.append((x[ix], b.reshape(-1,3)[ix], y.reshape(-1,3)[ix]))
    return tuple(np.vstack(items) for items in zip(*batches))


def offset(method, base):
    columns = [0 if method.endswith('rate') else 1, 2]
    return base[...,columns] if method.startswith('residual') else np.zeros_like(base[...,columns])


def train_one(job):
    method, start, transition = job
    def data(seeds):
        x, b, y = sample(seeds,transition)
        return x, y[:,[0 if method.endswith('rate') else 1, 2]] - offset(method,b)
    x,y = data(TRAIN)
    vx,vy = data(VALID)
    rng = np.random.default_rng(start)
    params = []
    for n,m in [(28,32),(32,16),(16,2)]:
        params.extend([rng.normal(0,np.sqrt(2/(n+m)),(n,m)),np.zeros(m)])
    first,second = [[np.zeros_like(p) for p in params] for _ in range(2)]
    step, best, history = 0, np.inf, []
    for epoch in range(1,31):
        for ix in np.split(rng.permutation(len(y)),len(y)//512):
            step += 1
            for j,g in enumerate(gradients(x[ix],y[ix],params)):
                first[j] = .9*first[j]+.1*g
                second[j] = .999*second[j]+.001*g*g
                params[j] -= .002*(first[j]/(1-.9**step))/(np.sqrt(second[j]/(1-.999**step))+1e-8)
        error = forward(vx,params)[-1]-vy
        mse = (error**2).mean(0)
        history.append([method,start,epoch,*mse,mse.sum()])
        if mse.sum() < best:
            best = mse.sum()
            np.savez(OUT/f'{method}_{start}.npz',*params)
    return history


def model(method,start):
    with np.load(OUT/f'{method}_{start}.npz',allow_pickle=False) as saved:
        return [saved[f'arr_{i}'] for i in range(6)]


def infer(method, features, obs, params=None):
    x, b, need = features
    if method == 'reactive':
        missing = gap(actual(obs[H-1:]),need)
        return missing, (missing>0).astype(float)
    if method in RULES:
        return (gap(24*b[...,0],need) if method=='two_rate' else b[...,1]), b[...,2]
    z = forward(x,params)[-1].reshape(*b.shape[:-1],2)
    z = (z + offset(method,b)).clip(0,1)
    missing = gap(24*z[...,0],need) if method.endswith('rate') else z[...,0]
    return missing,z[...,1]


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    transition = transitions()
    (OUT/'transition.json').write_text(json.dumps(transition)+'\n')
    jobs = [(m,s,transition) for m in MODELS for s in STARTS]
    with ProcessPoolExecutor(max_workers=4) as pool, (OUT/'validation.csv').open('w') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['method','start','epoch','value_mse','probability_mse','combined'])
        for job,history in zip(jobs,pool.map(train_one,jobs)):
            writer.writerows(history)
            print(job[:2], min(history,key=lambda r:r[-1])[2],flush=True)
