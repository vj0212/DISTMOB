"""Exploratory 3D Helmholtz reconstruction with three heights of probes."""
import csv
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from field import K, objective, sources, complex_field, fit
from experiment import OUT, GRID, motion, radio, plans, measure, arrivals, gap

SEEDS3 = range(901,921)
WIDTH3 = 192


def spherical(x,src):
    xy,phase = src
    r = np.sqrt(np.sum((x[:,None,None,:2]-xy)**2,axis=-1)+(2-x[:,2,None,None])**2)
    return (1.4*np.exp(1j*K*r)/r*phase).sum(-1)


def directions(n):
    j = np.arange(n)
    z = 1-(2*j+1)/n
    phi = j*np.pi*(3-np.sqrt(5))
    r = np.sqrt(1-z*z)
    return np.stack([r*np.cos(phi),r*np.sin(phi),z])


def training_inputs(seed,dim):
    rng = np.random.default_rng(seed+20000)
    freq = rng.normal(size=(dim,WIDTH3))
    freq /= np.linalg.norm(freq,axis=0)
    freq *= rng.uniform(.55,1.45,WIDTH3)
    params = [freq,rng.uniform(-np.pi,np.pi,WIDTH3),rng.normal(0,.05,(WIDTH3,12))]
    collocation = rng.uniform(-1,1,(384,dim))
    if dim==3:
        collocation[:,2] *= .25
    return params,collocation


def survey3(seed,src):
    rng = np.random.default_rng(seed+10000)
    xy = rng.uniform(-1,1,(96,2))
    x = np.column_stack([xy,np.repeat([0.,.25,-.25],32)])
    noise = rng.normal(0,.05,(96,6,2))
    err = noise[...,0]+1j*noise[...,1]
    central = x.copy()
    central[:,2] = 0
    return x,spherical(x,src)+err,spherical(central,src)+err


def run(seed):
    src = sources(seed)
    pos,demand = motion(seed)
    traffic = arrivals(demand[1:])
    x,y,central = survey3(seed,src)
    queries = np.vstack([GRID,pos[:-1].reshape(-1,2)])
    queries = np.column_stack([queries,np.zeros(len(queries))])
    truth = spherical(queries[:len(GRID)],src)
    future = np.column_stack([pos[1:].reshape(-1,2),np.zeros(240*24)])
    service = radio(spherical(future,src)).reshape(240,24,6)
    def basis(z):
        return np.exp(1j*K*z@directions(WIDTH3))/np.sqrt(WIDTH3)
    a = basis(x)
    coef = a.conj().T@np.linalg.solve(a@a.conj().T+.01*np.eye(len(x)),y)
    rows = []
    for name,dim,count in [('pinn2_32',2,32),('pinn2_96',2,96),('sine3',3,96),
                           ('pinn3',3,96),('plane3',3,96)]:
        if name=='plane3':
            result = basis(queries)@coef
        else:
            params = fit(seed,x[:count,:dim],(central if dim==2 else y)[:count],
                         float(name!='sine3'),setup=training_inputs(seed,dim))
            result = complex_field(queries[:,:dim],params)
        grid = result[:len(GRID)]
        nmse = np.sum(abs(truth-grid)**2)/np.sum(abs(truth)**2)
        guess = radio(result[len(GRID):]).reshape(240,24,6)
        path = plans(gap(guess,demand[:-1,:,None]),seed,.55)
        rows.append([seed,name,nmse,*measure(path,service,traffic)])
    return rows


if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = [r for batch in pool.map(run,SEEDS3) for r in batch]
    with (OUT/'volume.csv').open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow('seed method nmse offered delivered dropped pending loss switch mean_ms p95_ms jitter_ms'.split())
        writer.writerows(rows)
