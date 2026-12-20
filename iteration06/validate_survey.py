"""Score an externally calibrated six-channel complex survey on held-out locations.

Rows are x_m,y_m,split,re0,im0,...,re5,im5. Split values are fit or test.
No phases are inferred from RSSI. Caller must supply a common phase reference.
"""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from experiment import build_maps


def read_survey(path,wavelength):
    if not np.isfinite(wavelength) or wavelength <= 0:
        raise ValueError('positive wavelength in metres required')
    names = [f'{part}{i}' for i in range(6) for part in ('re','im')]
    with Path(path).open() as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ['x_m','y_m','split',*names]:
            raise ValueError('expected x_m,y_m,split and six complex pairs')
        rows = list(reader)
    if set(r['split'] for r in rows) != {'fit','test'}:
        raise ValueError('both fit and test required')
    xy = np.array([[float(r[k]) for k in ('x_m','y_m')] for r in rows])/wavelength
    if not np.isfinite(xy).all() or np.max(abs(xy))>1:
        raise ValueError('center locations in the two-wavelength square')
    values = np.array([[float(r[k]) for k in names] for r in rows])
    if not np.isfinite(values).all():
        raise ValueError('non-finite field')
    fit = np.array([r['split']=='fit' for r in rows])
    if {tuple(v) for v in xy[fit]} & {tuple(v) for v in xy[~fit]}:
        raise ValueError('location shared across splits')
    return xy, values[:,::2]+1j*values[:,1::2], fit


def score(path,wavelength):
    x,y,train = read_survey(path,wavelength)
    scale = np.sqrt(np.mean(abs(y[train])**2,axis=0))
    if np.any(scale==0) or np.any(np.sum(abs(y[~train])**2,axis=0)==0):
        raise ValueError('each link must have nonzero field energy in both splits')
    maps,_ = build_maps(1701,x[train],y[train]/scale)
    return {name:(np.sum(abs(fn(x[~train])*scale-y[~train])**2,axis=0)/
                  np.sum(abs(y[~train])**2,axis=0)).tolist() for name,fn in maps.items()}


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path')
    p.add_argument('--wavelength-m',type=float,required=True)
    args = p.parse_args()
    print(json.dumps(score(args.path,args.wavelength_m),indent=2))
