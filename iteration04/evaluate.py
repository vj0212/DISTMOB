"""Tune switching costs on development data, freeze them, then test."""
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter_ns
import numpy as np

from forecast import DEV, TEST, H, METHODS, OUT, SCENES, observe, predict, actual, load_model
from network import Frame, USERS, initial
from control import assign
from packets import arrivals, fifo, delays
from study import schedule

GRID = (.10, .20, .30, .45, .60, .80, 1.15)
BUDGET = .02


def simulate(seed, estimates, demand_history, truth, traffic, weight, flex=False):
    previous = initial(seed)
    moves, rates = [], []
    for guess, need, realized in zip(estimates, demand_history, truth, strict=True):
        # Exclude the old six-step proxy and hidden simulator penalties.
        frame = Frame(None, need, guess, 0.)
        plan = assign(frame, previous, weight, flex)
        moves.append(plan != previous)
        rates.append(realized[USERS, plan] / np.bincount(plan, minlength=6)[plan])
        previous = plan
    bits = schedule(np.array(rates), np.array(moves), 20)
    admitted, sent, dropped, pending = fifo(traffic, bits)
    mean, p95, jitter = delays(admitted, sent)
    return dict(offered=traffic.sum(), delivered=sent.sum(), dropped=dropped.sum(),
                pending=pending.sum(), loss=dropped.sum()/traffic.sum(),
                switch=np.mean(moves), mean_ms=mean, p95_ms=p95, jitter_ms=jitter)


def run(job):
    seed, scene, settings = job
    obs, demand = observe(seed, scene)
    truth = actual(obs[H:])
    traffic = arrivals(demand[H:])
    params = load_model()
    rows = []
    for method in METHODS:
        estimates = predict(obs[:-1], scene, method, params)
        err = estimates - truth
        cache = {}
        for label, weight, flexible in settings[method]:
            if (weight, flexible) not in cache:
                cache[weight, flexible] = simulate(seed, estimates, demand[H-1:-1],
                                                  truth, traffic, weight, flexible)
            rows.append(dict(seed=seed, scene=scene, method=method, setting=label,
                             weight=weight, mae=np.abs(err).mean(), rmse=np.sqrt((err**2).mean()),
                             **cache[weight, flexible]))
    return rows


def collect(pool, seeds, scenes, settings, name):
    jobs = [(seed, scene, settings) for seed in seeds for scene in scenes]
    rows = [row for result in pool.map(run, jobs) for row in result]
    with (OUT/name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return rows


def select(rows):
    expected = {(s,c,m,w) for s in DEV for c in ('light','heavy') for m in METHODS for w in GRID}
    keys = {(r['seed'],r['scene'],r['method'],r['weight']) for r in rows}
    if keys != expected or len(rows) != len(keys):
        raise ValueError('Expected the full development grid only')

    def avg(m, w, metric):
        return np.mean([r[metric] for r in rows if r['method']==m and r['weight']==w])

    eligible = {m: [w for w in GRID if avg(m,w,'switch') <= BUDGET] for m in METHODS}
    common = [w for w in GRID if all(w in eligible[m] for m in METHODS)]
    selected = min(common, key=lambda w: np.mean([avg(m,w,'loss') for m in METHODS]),
                   default=GRID[-1])
    matched = {m: min(eligible[m] or GRID, key=lambda w: abs(avg(m,w,'switch')-BUDGET))
               for m in METHODS}
    return dict(common=selected, feasible=bool(common), matched=matched, budget=BUDGET)


def benchmark():
    # Single decision (144 links), warm model, single BLAS thread, no I/O or solver.
    params = load_model()
    obs, _ = observe(331, 'light')
    timings = {}
    for method in METHODS:
        predict(obs[:H], 'light', method, params)
        ns = []
        for i in range(1000):
            history = obs[i%200:i%200+H]
            start = perf_counter_ns()
            predict(history, 'light', method, params)
            ns.append(perf_counter_ns()-start)
        timings[method] = dict(median_us=np.median(ns)/1000, p95_us=np.percentile(ns,95)/1000)
    (OUT/'timings.json').write_text(json.dumps(timings, indent=2)+'\n')


def main():
    with ProcessPoolExecutor(max_workers=4) as pool:
        grid = {m: [('sweep',w,False) for w in GRID] for m in METHODS}
        dev = collect(pool, DEV, ('light','heavy'), grid, 'development.csv')
        lock = select(dev)
        (OUT/'lock.json').write_text(json.dumps(lock,indent=2)+'\n')
        print(lock, flush=True)
        flex = {m: [('flex',lock['common'],True)] for m in METHODS}
        collect(pool, DEV, ('light','heavy'), flex, 'quota.csv')
        settings = {m: [('common',lock['common'],False),('matched',lock['matched'][m],False)]
                    for m in METHODS}
        collect(pool, TEST, SCENES, settings, 'confirmation.csv')
    benchmark()


if __name__ == '__main__':
    main()
