"""Frozen decisions, paired packet replays. Run with python study.py."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv

import numpy as np

from network import journey, initial, USERS, full_rate, service
from control import assign, greedy, hysteresis
from packets import arrivals, fifo, delays, TICK_MS

ROOT = Path(__file__).resolve().parent / 'results'
SEEDS = range(201, 221)
METHODS = ('fixed-0.10', 'fixed-1.15', 'fixed-0', 'load', 'hyst-9', 'flex-0.10')
CASES = ((0, False), (20, False), (50, False), (20, True))


def decisions(seed, frames, method):
    previous = initial(seed)
    plans = [previous]
    for f in frames:
        if method == 'load':
            new = greedy(f.signal)
        elif method == 'hyst-9':
            new = hysteresis(f.signal, previous, 9.)
        else:
            name, weight = method.split('-')
            new = assign(f, previous, float(weight), name == 'flex')
        plans.append(new)
        previous = new
    return np.array(plans)


def cochannel(frame, plan):
    """Pair APs 0/3, 1/4 and 2/5. Assume continuous interfering transmissions."""
    other = (plan + 3) % 6
    interference = 10**(frame.signal[USERS, other]/10)
    sinr = frame.signal[USERS, plan] - 10*np.log10(1 + interference)
    return full_rate(sinr) / np.bincount(plan, minlength=6)[plan]


def schedule(rates, moves, pause):
    if pause < 0 or pause > 100 or pause % TICK_MS:
        raise ValueError('pause must be a multiple of 10 ms within one decision')
    ticks = np.arange(len(rates)*10)
    blocked = moves[ticks//10] & ((ticks % 10)[:, None]*TICK_MS < pause)
    bits = np.floor(rates[ticks//10]*1000*TICK_MS).astype(np.int64)
    return np.where(blocked, 0, bits)


def run(seed):
    frames = list(journey(seed))
    needs = np.stack([f.demand for f in frames])
    traffic = arrivals(needs)
    records, devices, mobility = [], [], []
    for method in METHODS:
        plans = decisions(seed, frames, method)
        moves = plans[1:] != plans[:-1]
        returns = ((plans[2:] == plans[:-2]) & moves[1:]).sum(0)
        normal, stress = [np.stack([fn(f, p) for f, p in zip(frames, plans[1:])])
                          for fn in (service, cochannel)]
        for pause, reuse in CASES:
            rate = stress if reuse else normal
            bits = schedule(rate, moves, pause)
            severe = (bits.reshape(-1, 10, 24).sum(1) < .5*needs*100000).sum(0)
            admitted, sent, lost, remaining = fifo(traffic, bits)
            mean, p95, jitter = delays(admitted, sent)
            total = traffic.sum()
            records.append(dict(seed=seed, policy=method, pause_ms=pause, reuse=int(reuse),
                                offered=total, delivered=sent.sum(), dropped=lost.sum(),
                                backlog=remaining.sum(), loss=lost.sum()/total,
                                mean_ms=mean, p95_ms=p95, jitter_ms=jitter,
                                switch=moves.mean(), returns=returns.sum(),
                                severe=severe.sum()/moves.size))
            if pause == 20 and not reuse:
                devices.extend(zip([seed]*24, [method]*24, USERS, traffic.sum(0), sent.sum(0),
                                   lost, remaining, moves.sum(0), returns, severe))
    # Isolate the boundary convention with the same random input stream.
    for reflected, replay in [(False, list(journey(seed, reflect=False))), (True, frames)]:
        plans = decisions(seed, replay, METHODS[0])
        rates = np.stack([service(f, p) for f, p in zip(replay, plans[1:])])
        mobility.append([seed, int(reflected), (rates < needs).mean(),
                         (plans[1:] != plans[:-1]).mean()])
    return records, devices, mobility


def save(name, header, rows):
    with (ROOT / name).open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)


if __name__ == '__main__':
    ROOT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        batches = list(pool.map(run, SEEDS))
    records, devices, mobility = [[r for b in batches for r in b[i]] for i in range(3)]
    save('replays.csv', ' '.join(records[0]), [r.values() for r in records])
    save('devices.csv', 'seed policy device offered delivered dropped backlog switches returns severe', devices)
    save('boundaries.csv', 'seed reflected outage switch', mobility)
