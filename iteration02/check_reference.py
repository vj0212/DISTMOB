"""Optional parity check. Only reads historical CSV data, never the old Python code."""
import csv
from pathlib import Path
import sys

import numpy as np

from control import measure
from network import journey


def check(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    for seed in range(11, 21):
        frames = list(journey(seed))
        for name, policy, value in [('stable_global', 'fixed', 1.15), ('load_aware', 'load', 0.)]:
            ref, = [r for r in rows if r['model'] == 'equal_airtime'
                    and r['policy'] == name and int(r['seed']) == seed]
            actual = measure(seed, frames, policy, value)
            for key, old in [('outage','outage'), ('switch','handover'),
                             ('p05','p05_mbps'), ('served','served')]:
                np.testing.assert_allclose(actual[key], float(ref[old]), rtol=0, atol=1e-10,
                                           err_msg=f'{seed} {name} {key}')
    print('80 reference values matched')


if __name__ == '__main__':
    check(Path(sys.argv[1]))
