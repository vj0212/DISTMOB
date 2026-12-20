"""Forecast one-step full-slot rates from eight consecutive radio surveys."""
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'iteration03'))
from network import full_rate, journey

OUT = HERE/'results'
TRAIN, VALID, DEV, TEST = range(301,317), range(321,325), range(331,337), range(401,421)
SCENES = {'light': (.2, .8), 'heavy': (.8, .8), 'fast': (.5, .15)}
METHODS = ('blind', 'stale', 'reactive', 'markov', 'neural')
H = 8


def observe(seed, scene, steps=240):
    frames = list(journey(seed, steps))
    signal = np.stack([f.signal for f in frames])
    partner = np.roll(signal, 3, axis=2)
    occupancy, memory = SCENES[scene]
    rng = np.random.default_rng(seed + 50000)
    on = rng.random(6) < occupancy
    flags = []
    for _ in frames:
        flags.append(on)
        on = rng.random(6) < memory*on + (1-memory)*occupancy
    activity = np.broadcast_to(np.array(flags)[:, None, :], signal.shape)
    return np.stack([signal, partner, activity], axis=-1), np.stack([f.demand for f in frames])


def links(obs):
    quiet = full_rate(obs[..., 0])
    busy = full_rate(obs[..., 0] - 10*np.log10(1 + 10**(obs[..., 1]/10)))
    return quiet, busy


def actual(obs):
    quiet, busy = links(obs)
    return np.where(obs[..., 2], busy, quiet)


def windows(obs):
    # Axes are decision, device, AP, feature, then oldest-to-newest lag.
    scaled = (obs - [8., 8., .5]) / [10., 10., .5]
    return np.lib.stride_tricks.sliding_window_view(scaled, H, axis=0).reshape(-1, 3*H)


def forward(x, params):
    a, b, c, d, e, f = params
    u = np.tanh(x @ a + b)
    v = np.tanh(u @ c + d)
    return u, v, v @ e + f


def gradients(x, y, params):
    u, v, z = forward(x, params)
    dz = 2*(z-y)/len(y)
    dv = (dz @ params[4].T)*(1-v*v)
    du = (dv @ params[2].T)*(1-u*u)
    return [x.T@du, du.sum(0), u.T@dv, dv.sum(0), v.T@dz, dz.sum(0)]


def predict(obs, scene, method, params):
    """Input ends at the last observed frame. No target or future demand argument."""
    now = obs[H-1:]
    if method == 'neural':
        z = forward(windows(obs), params)[2]
        return np.clip(12*(z+1), 0, 24).reshape(now.shape[:-1])
    if method == 'stale':
        return actual(obs[H-2:-1])
    if method == 'blind':
        return full_rate(now[..., 0])
    if method == 'reactive':
        return actual(now)
    if method == 'markov':
        quiet, busy = links(now)
        p, rho = SCENES[scene]
        prob = rho*now[..., 2] + (1-rho)*p
        return np.clip(quiet*(1-prob) + busy*prob, 0, 24)
    raise ValueError(method)


def samples(seeds):
    xs, ys = [], []
    for seed in seeds:
        obs, _ = observe(seed, 'light' if seed % 2 else 'heavy')
        # Subsample 4096 links per journey to bound duplication and training cost.
        y = actual(obs[H:]).reshape(-1, 1)
        ix = np.random.default_rng(seed).choice(len(y), 4096, replace=False)
        xs.append(windows(obs[:-1])[ix])
        ys.append(y[ix]/12-1)
    return np.vstack(xs), np.vstack(ys)


def train():
    x, y = samples(TRAIN)
    vx, vy = samples(VALID)
    rng = np.random.default_rng(42)
    params = []
    for n, m in [(24,32), (32,16), (16,1)]:
        params.extend([rng.normal(0, np.sqrt(2/(n+m)), (n,m)), np.zeros(m)])
    first, second = [[np.zeros_like(p) for p in params] for _ in range(2)]
    best, step, history = np.inf, 0, []
    OUT.mkdir(exist_ok=True)
    for epoch in range(1, 31):
        for ix in np.split(rng.permutation(len(y)), len(y)//512):
            step += 1
            for j, g in enumerate(gradients(x[ix], y[ix], params)):
                first[j] = .9*first[j] + .1*g
                second[j] = .999*second[j] + .001*g*g
                params[j] -= .002*(first[j]/(1-.9**step))/(np.sqrt(second[j]/(1-.999**step))+1e-8)
        def rmse(a, b):
            return 12*np.sqrt(np.mean((forward(a, params)[2]-b)**2))
        score = rmse(vx, vy)
        history.append((epoch, rmse(x,y), score))
        if score < best:
            best = score
            np.savez(OUT/'model.npz', *params)
    np.savetxt(OUT/'learning.csv', history, fmt=['%d','%.9f','%.9f'], delimiter=',',
               header='epoch,train_rmse,validation_rmse', comments='')
    print('Best validation RMSE', best)


def load_model():
    with np.load(OUT/'model.npz', allow_pickle=False) as weights:
        return [weights[f'arr_{i}'] for i in range(6)]


if __name__ == '__main__':
    train()
