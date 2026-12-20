"""Audit the paired experiment and generate the numerical evidence."""
import csv
import json
from collections import defaultdict
import numpy as np
from scipy.stats import t
from study import ROOT, SEEDS, METHODS, CASES


def read(name):
    with (ROOT/name).open() as stream:
        return list(csv.DictReader(stream))


def summarize():
    groups = defaultdict(dict)
    for row in read('replays.csv'):
        key = row['policy'], int(row['pause_ms']), int(row['reuse'])
        seed = int(row['seed'])
        if seed in groups[key]:
            raise ValueError('Duplicate replay')
        if int(row['offered']) != sum(int(row[k]) for k in ('delivered','dropped','backlog')):
            raise ValueError('Unaccounted packet')
        groups[key][seed] = row
    if set(groups) != {(m, p, int(i)) for m in METHODS for p, i in CASES}:
        raise ValueError('Unexpected scenario grid')
    if any(set(g) != set(SEEDS) for g in groups.values()):
        raise ValueError('Missing journey')
    devices = defaultdict(list)
    for row in read('devices.csv'):
        if int(row['offered']) != sum(int(row[k]) for k in ('delivered','dropped','backlog')):
            raise ValueError('Device packet imbalance')
        devices[int(row['seed']), row['policy']].append(row)
    for s in SEEDS:
        if len({g[s]['offered'] for g in groups.values()}) != 1:
            raise ValueError('Traffic differs across replays')
        for m in METHODS:
            rows = devices[s, m]
            if sorted(int(r['device']) for r in rows) != list(range(24)):
                raise ValueError('Missing device')
            for k in ('delivered','offered','dropped','backlog','returns'):
                if sum(int(r[k]) for r in rows) != int(groups[m,20,0][s][k]):
                    raise ValueError('Device totals differ')
    metrics = 'loss mean_ms p95_ms jitter_ms switch returns severe backlog'.split()
    means = {f'{m}/{p}/{i}': {k: float(np.mean([float(r[k]) for r in group.values()]))
                              for k in metrics} for (m,p,i), group in groups.items()}
    change = np.array([100*(float(groups['fixed-0.10',20,0][s]['loss']) -
                            float(groups['fixed-1.15',20,0][s]['loss'])) for s in SEEDS])
    width = t.ppf(.975, len(change)-1)*change.std(ddof=1)/np.sqrt(len(change))
    boundaries = read('boundaries.csv')
    wall = {label: {k: float(np.mean([float(r[k]) for r in boundaries if r['reflected']==flag]))
                    for k in ['outage','switch']} for label,flag in [('old','0'),('reflected','1')]}
    return dict(means=means, boundary=wall, lower_loss_count=int((change<0).sum()),
                loss_difference_pp=[change.mean()-width,change.mean(),change.mean()+width])


if __name__ == '__main__':
    (ROOT/'summary.json').write_text(json.dumps(summarize(), indent=2, allow_nan=False)+'\n')
