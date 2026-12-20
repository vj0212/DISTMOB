"""Map errors, paired comparisons and a separate ns-3 point-to-point check."""
import csv
import json
import numpy as np
from scipy.stats import t
from experiment import OUT,SEEDS,CASES
from packets import fifo,delays


def queue_check():
    output = []
    with (OUT/'ns3.csv').open() as f:
        for row in csv.DictReader(f):
            offered = (2+np.arange(1000)%2)[:,None]
            cap = np.full_like(offered,int(row['bps'])//100)
            accepted,sent,lost,pending = fifo(offered,cap)
            delay = delays(accepted,sent)[0]
            output.append(dict(bps=int(row['bps']),ns_delivered=int(row['delivered']),
                               ns_dropped=int(row['dropped']),ns_pending=int(row['pending']),
                               ns_delay=float(row['mean_ms']),delivered=int(sent.sum()),
                               dropped=int(lost[0]),pending=int(pending[0]),delay=delay))
    return output


def summary():
    with (OUT/'maps.csv').open() as f:
        rows = list(csv.DictReader(f))
    data = {(int(r['seed']),r['case'],r['method']):r for r in rows}
    methods = ['nearest','sine','pinn','plane','exact']
    expected = {(s,c,m) for s in SEEDS for c in CASES for m in methods}
    expected.update((s,'sparse','wrong_k') for s in SEEDS)
    if set(data)!=expected or len(data)!=len(rows):
        raise ValueError('Unpaired grid')
    for (s,c,m),r in data.items():
        if int(r['offered'])!=sum(int(r[k]) for k in ('delivered','dropped','pending')):
            raise ValueError('Packet mismatch')
        if r['offered']!=data[s,'sparse','sine']['offered']:
            raise ValueError('Unequal demand')
    report = {}
    for case in CASES:
        def metric(m,k):
            return np.array([float(data[s,case,m][k]) for s in SEEDS])
        means = {m:{k:metric(m,k).mean() for k in 'nmse rmse loss switch mean_ms p95_ms'.split()}
                 for m in methods+(['wrong_k'] if case=='sparse' else [])}
        contrasts = {}
        for baseline in ('sine','plane','nearest'):
            d = 100*(metric('pinn','loss')-metric(baseline,'loss'))
            hw = t.ppf(.975,len(d)-1)*d.std(ddof=1)/np.sqrt(len(d))
            contrasts[baseline] = [d.mean()-hw,d.mean(),d.mean()+hw,int((d<0).sum())]
        report[case] = dict(means=means,pinn_minus_other_pp=contrasts)
    return report


if __name__=='__main__':
    (OUT/'summary.json').write_text(json.dumps(summary(),indent=2,allow_nan=False)+'\n')
    (OUT/'queue.json').write_text(json.dumps(queue_check(),indent=2)+'\n')
