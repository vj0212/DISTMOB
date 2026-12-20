"""Select on development journeys, then evaluate the locked policies on new journeys."""
import csv
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from network import journey
from control import measure

OUT = Path(__file__).resolve().parent / "results"
DEV = range(11, 21)
TEST = range(101, 131)
BUDGET = .02
WEIGHTS = (0., .025, .05, .1, .15, .2, .3, .4, .6, .8, 1., 1.15)
MARGINS = (0., 1.8, 3., 5., 7., 9., 11., 13., 15., 18., 22., 26., 30.)


def run(job):
    seed, methods = job
    frames = list(journey(seed))
    return [measure(seed, frames, p, v) for p, v in methods]


def collect(pool, seeds, methods, filename):
    batches = pool.map(run, [(s, methods) for s in seeds])
    rows = [row for batch in batches for row in batch]
    with (OUT / filename).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return rows


def select(rows):
    if set(r['seed'] for r in rows) != set(DEV):
        raise ValueError("Selection requires only the development seeds")
    def avg(policy, v, key):
        return np.mean([r[key] for r in rows if (r['policy'], r['value']) == (policy, v)])
    eligible = [w for w in WEIGHTS if avg('fixed', w, 'switch') <= BUDGET]
    if not eligible:
        raise ValueError('No feasible weight')
    weight = min(eligible, key=lambda w: (avg('fixed', w, 'outage'), w))
    target = avg('fixed', weight, 'switch')
    margin = min(MARGINS, key=lambda m: abs(avg('hysteresis', m, 'switch') - target))
    return weight, margin


def main():
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        grid = [('fixed', w) for w in WEIGHTS] + [('hysteresis', m) for m in MARGINS]
        dev = collect(pool, DEV, grid, 'development.csv')
        weight, margin = select(dev)
        methods = list(dict.fromkeys([('fixed', 1.15), ('fixed', 0.), ('fixed', weight),
                                     ('flex', weight), ('load', 0.), ('hysteresis', 1.8),
                                     ('hysteresis', margin)]))
        lock = dict(budget=BUDGET, weight=weight, margin=margin, methods=methods)
        (OUT / 'selection.json').write_text(json.dumps(lock, indent=2) + '\n')
        print(lock, flush=True)
        collect(pool, TEST, methods, 'confirmation.csv')


if __name__ == '__main__':
    main()
