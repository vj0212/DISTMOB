"""Audit complete pairs and calculate seed-level contrasts."""
import csv
import json
import numpy as np
from scipy.stats import t
from forecast import OUT, TEST, METHODS, SCENES
from evaluate import select


def read(name):
    with (OUT/name).open() as f:
        return [{k: v if k in ('method','scene','setting') else float(v)
                 for k,v in row.items()} for row in csv.DictReader(f)]


def interval(values):
    x = np.asarray(values)
    width = t.ppf(.975,len(x)-1)*x.std(ddof=1)/np.sqrt(len(x))
    return dict(mean=x.mean(), low=x.mean()-width, high=x.mean()+width,
                negative=int((x<0).sum()))


def analyze():
    dev = read('development.csv')
    lock = json.loads((OUT/'lock.json').read_text())
    if select(dev) != lock:
        raise ValueError('Selection mismatch')
    rows = read('confirmation.csv')
    expected = {(s,c,m,k) for s in TEST for c in SCENES for m in METHODS for k in ('common','matched')}
    lookup = {(r['seed'],r['scene'],r['method'],r['setting']):r for r in rows}
    if set(lookup) != expected or len(rows)!=len(expected):
        raise ValueError('Missing or duplicate paired observation')
    for (s,c,m,k),r in lookup.items():
        if r['weight'] != (lock[k] if k=='common' else lock[k][m]):
            raise ValueError('Weight changed after lock')
        if r['offered'] != lookup[s,c,'blind','common']['offered']:
            raise ValueError('Different traffic')
        if r['offered'] != r['delivered']+r['dropped']+r['pending']:
            raise ArithmeticError('Lost packet count')
    keys = ('rmse','mae','loss','switch','mean_ms','p95_ms','jitter_ms','pending')
    means, contrasts = {}, {}
    for setting in ('common','matched'):
        for label, scenes in [('familiar',('light','heavy'))]+[(c,[c]) for c in SCENES]:
            result = {}
            for m in METHODS:
                result[m] = {key:np.mean([lookup[s,c,m,setting][key] for s in TEST for c in scenes])
                             for key in keys}
            name = setting+'/'+label
            means[name] = result
            contrasts[name] = interval([100*np.mean([lookup[s,c,'neural',setting]['loss']-
                                                     lookup[s,c,'markov',setting]['loss']
                                                     for c in scenes]) for s in TEST])
    quota = read('quota.csv')
    def average(rows):
        return {m: {k:np.mean([r[k] for r in rows if r['method']==m])
                    for k in ['loss','switch']} for m in METHODS}
    return dict(means=means, neural_minus_markov_pp=contrasts,
                development_fixed=average([r for r in dev if r['weight']==lock['common']]),
                development_flex=average(quota))


if __name__ == '__main__':
    (OUT/'summary.json').write_text(json.dumps(analyze(), indent=2, allow_nan=False)+'\n')
