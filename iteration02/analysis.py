"""Report mean outcomes and uncertainty for paired whole journeys."""
import csv
import json
from pathlib import Path

import numpy as np
from scipy.stats import t

ROOT = Path(__file__).resolve().parent / 'results'
METRICS = ('outage', 'switch', 'p05', 'served', 'unbalanced')


def grouped(name):
    groups = {}
    with (ROOT / name).open() as f:
        for row in csv.DictReader(f):
            key = row['policy'], float(row['value'])
            seed = int(row['seed'])
            bucket = groups.setdefault(key, {})
            if seed in bucket:
                raise ValueError('Duplicate seed')
            bucket[seed] = [float(row[k]) for k in METRICS]
    required = set(range(101, 131)) if name == 'confirmation.csv' else set(range(11, 21))
    if not groups or any(set(b) != required for b in groups.values()):
        raise ValueError('Incomplete paired sample')
    return {k: np.array([b[i] for i in sorted(required)]) for k, b in groups.items()}


def interval(delta):
    half = t.ppf(.975, len(delta)-1)*delta.std(ddof=1)/np.sqrt(len(delta))
    return [float(delta.mean()+x) for x in (-half, 0, half)]


def summarize():
    lock = json.loads((ROOT/'selection.json').read_text())
    groups = grouped('confirmation.csv')
    if set(groups) != {tuple(m) for m in lock['methods']}:
        raise ValueError('Methods differ from the locked selection')
    chosen = groups['fixed', lock['weight']]
    report = {}
    for key, values in groups.items():
        diff = chosen - values
        report['%s %g' % key] = dict(
            mean=dict(zip(METRICS, values.mean(0).tolist())),
            journeys_over_budget=int((values[:, 1] > lock['budget']).sum()),
            chosen_has_lower_outage=int((diff[:, 0] < 0).sum()),
            chosen_minus_row_95pct={m: interval(d) for m, d in zip(METRICS, diff.T)})
    return report


if __name__ == '__main__':
    (ROOT/'summary.json').write_text(json.dumps(summarize(), indent=2) + '\n')
