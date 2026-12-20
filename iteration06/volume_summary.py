import csv
import json
import numpy as np
from scipy.stats import t
from volume import SEEDS3,OUT

NAMES = ['pinn2_32','pinn2_96','sine3','pinn3','plane3']


def report():
    with (OUT/'volume.csv').open() as f:
        rows = list(csv.DictReader(f))
    d = {(int(r['seed']),r['method']):r for r in rows}
    if set(d)!={(i,m) for i in SEEDS3 for m in NAMES} or len(rows)!=len(d):
        raise ValueError('Unpaired data')
    for (s,m),r in d.items():
        if int(r['offered'])!=sum(int(r[k]) for k in ('delivered','dropped','pending')):
            raise ArithmeticError('conservation')
        if r['offered']!=d[s,'pinn3']['offered']:
            raise ValueError('demand mismatch')
    def values(m,key):
        return np.array([float(d[s,m][key]) for s in SEEDS3])
    means = {m:{k:values(m,k).mean() for k in ('nmse','loss','switch','mean_ms')} for m in NAMES}
    contrasts = {}
    for m in NAMES:
        delta = 100*(values('pinn3','loss')-values(m,'loss'))
        width = t.ppf(.975,len(delta)-1)*delta.std(ddof=1)/np.sqrt(len(delta))
        contrasts[m] = [delta.mean()-width,delta.mean(),delta.mean()+width,int((delta<0).sum())]
    return dict(means=means,pinn3_minus_other_pp=contrasts)


if __name__=='__main__':
    (OUT/'volume.json').write_text(json.dumps(report(),indent=2)+'\n')
