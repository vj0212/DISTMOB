"""Confirm complete, paired observation sets. Use the journey as the unit of inference."""
import csv
import json
import numpy as np
from scipy.stats import t

from learning import OUT, TEST, METHODS, RULES, STARTS
from replay import select, SCHEDULE, CASES, FAMILIAR


def read(name):
    with (OUT/name).open() as f:
        return list(csv.DictReader(f))


def development():
    return [[int(r['seed']),r['scene'],r['method'],int(r['start']),
             *map(int,list(r.values())[4:])] for r in read('development.csv')]


def interval(values):
    a = np.asarray(values)
    half = t.ppf(.975,len(a)-1)*a.std(ddof=1)/np.sqrt(len(a))
    return dict(mean=a.mean(),low=a.mean()-half,high=a.mean()+half,
                negative=int(np.sum(a<0)))


def check():
    lock = json.loads((OUT/'lock.json').read_text())
    if lock != select(development())[0]:
        raise ValueError('Development choice changed')
    data = {}
    traffic = {}
    for c in CASES:
        for row in read(c+'.csv'):
            seed,m,i,k = int(row['seed']),row['method'],int(row['start']),row['setting']
            key = seed,c,m,i,k
            if key in data or row['scene']!=c:
                raise ValueError('Unexpected or duplicate row')
            if float(row['weight']) != (lock[m] if k=='budget' else .6):
                raise ValueError('Wrong cost')
            total = int(row['offered'])
            if total!=sum(int(row[x]) for x in ('delivered','dropped','pending')):
                raise ArithmeticError('Conservation failure')
            if traffic.setdefault(seed,total)!=total:
                raise ValueError('Different traffic within seed')
            data[key] = row
    expected = {(s,c,m,i,k) for s in TEST for c in CASES for m,i in SCHEDULE
                for k in ('budget','common')}
    if set(data)!=expected:
        raise ValueError('Incomplete grid')
    return data


def summarize():
    data = check()
    calibration = read('calibration.csv')
    stats, contrasts, restarts = {}, {}, {}
    for setting in ('budget','common'):
        for label,scenes in [('familiar',FAMILIAR)]+[(c,[c]) for c in CASES]:
            tag = setting+'/'+label
            results, losses = {}, {}
            for m in METHODS:
                starts = (0,) if m in RULES else STARTS
                def array(metric):
                    return np.array([[[float(data[s,c,m,i,setting][metric]) for i in starts]
                                      for c in scenes] for s in TEST])
                loss = array('loss')
                losses[m] = loss.mean(axis=(1,2))
                results[m] = {x:array(x).mean() for x in
                              'loss switch brier gap_mae mean_ms p95_ms jitter_ms pending'.split()}
                bins = [r for r in calibration if r['method']==m and r['scene'] in scenes]
                n = sum(int(r['n']) for r in bins)
                if n != len(TEST)*len(starts)*len(scenes)*232*144:
                    raise ValueError('Incomplete calibration')
                results[m]['ece'] = sum(int(r['n'])*abs(float(r['forecast'])-float(r['observed']))
                                        for r in bins)/n
                if label=='familiar' and setting=='budget':
                    restarts[m] = loss.mean(axis=(0,1)).tolist()
            stats[tag] = results
            pairs = [('residual_gap','direct_gap'),('residual_rate','direct_rate'),
                     ('direct_gap','direct_rate'),('residual_gap','residual_rate'),
                     ('two_gap','two_rate'),('residual_gap','reactive'),('residual_gap','two_gap')]
            contrasts[tag] = {a+' minus '+b:interval(100*(losses[a]-losses[b])) for a,b in pairs}
    return dict(means=stats,differences_pp=contrasts,loss_by_start=restarts)


if __name__ == '__main__':
    (OUT/'summary.json').write_text(json.dumps(summarize(),indent=2,allow_nan=False)+'\n')
