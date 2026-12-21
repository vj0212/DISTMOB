"""Freeze one complete 24-second simulation into a portable, offline HTML replay."""
import base64
import csv
import gzip
import json
import numpy as np

from mobility07 import (HERE, OUT, estimators, world, plans, radio, gap, arrivals,
                   survey, sources, measure)
from experiment import GRID
from replay import schedule
from packets import fifo
from mobility07 import METHODS

SEED = 1101


def pack(a,scale=1):
    q = np.rint(a*scale)
    if not (q.min()>=0 and q.max()<=255):
        raise ValueError('out of byte range')
    return base64.b64encode(gzip.compress(q.astype('u1').tobytes(),mtime=0)).decode()


def export():
    all_fits = list(estimators(SEED))
    pos,need,true,_ = world(SEED)
    probes,_ = survey(SEED,24,sources(SEED))
    lock = json.loads((OUT/'lock.json').read_text())
    summary = json.loads((OUT/'summary.json').read_text())
    package = dict(position=pack(pos+1,125), demand=pack(need[1:],40),
                   probes=probes.tolist(), models={},study=summary)
    traffic = arrivals(need[1:])
    with (OUT/'confirmation.csv').open() as f:
        expected = {r['method']:r for r in csv.DictReader(f) if int(r['seed'])==SEED
                    and int(r['start'])==0 and r['scenario']=='clean'}
    for m in METHODS:
        fits = [f for name,_,f in all_fits if name==m]
        grids = np.stack([radio(fn(GRID)) for fn in fits])
        survey_rate = radio(fits[0](pos[:-1].reshape(-1,2))).reshape(240,24,6)
        path = plans(gap(survey_rate,need[:-1,:,None]),SEED,lock[m]['weight'])
        served = np.take_along_axis(true,path[1:,:,None],axis=2)[...,0]/4
        estimate = np.take_along_axis(survey_rate,path[1:,:,None],axis=2)[...,0]/4
        moves = path[1:]!=path[:-1]
        bits = schedule(served,moves,20)
        admitted,sent,_,_ = fifo(traffic,bits)
        q = (admitted-sent).cumsum(0)[9::10]
        dropped = (traffic-admitted).reshape(240,10,24).sum(1)
        scores = measure(path,true,traffic)
        for value,key in zip(scores,('offered','delivered','dropped','pending','loss','switch',
                                     'mean_ms','p95_ms','jitter_ms')):
            np.testing.assert_allclose(float(expected[m][key]),value,atol=1e-9)
        package['models'][m] = dict(grid=pack(grids[0],10), spread=pack(grids.std(0),10),
            ap=pack(path), queue=pack(q), drop=pack(dropped), request=pack(estimate,40),
            capacity=pack(bits.reshape(240,10,24).sum(1)/1e5,40),
            loss=float(scores[4]), switches=float(scores[5]),weight=lock[m]['weight'])
        print(m, 'loss',scores[4], 'worst device',dropped.sum(0).argmax()+1,
              'first drop',np.argwhere(dropped>0)[:1])
    text = (HERE/'viewer.html.in').read_text(encoding='utf8')
    (HERE.parent/'DISTMOB.html').write_text(text.replace('__EXPERIMENT__',json.dumps(
        package,separators=(',',':'))),encoding='utf8')


if __name__=='__main__':
    export()
