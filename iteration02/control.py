"""Decision rules and paired journey measurements."""
import numpy as np
from scipy.optimize import linear_sum_assignment

from network import USERS, APS, full_rate, initial, service


def greedy(signal):
    link = full_rate(signal)
    counts = np.zeros(6, int)
    chosen = np.empty(24, int)
    for i in USERS:
        chosen[i] = np.argmax(link[i] / (counts + 1))
        counts[chosen[i]] += 1
    return chosen


def hysteresis(signal, previous, margin):
    best = signal.argmax(axis=1)
    improve = signal[USERS, best] - signal[USERS, previous]
    return np.where(improve > margin, best, previous)


# Fixed plan and each possible transfer of one slot from one AP to another.
QUOTAS = np.array([[4]*6] + [
    4 + (APS == target).astype(int) - (APS == source).astype(int)
    for source in APS for target in APS if target != source
])
SLOTS = np.stack([np.repeat(APS, q) for q in QUOTAS])


def assign(frame, previous, weight, flexible=False):
    """Solve exactly over the specified quota menu, rescoring all affected users."""
    end = 31 if flexible else 1
    q = QUOTAS[:end, None, :]
    rate = frame.predicted[None, :, :] / q
    served = np.minimum(rate, frame.demand[:, None]) / frame.demand[:, None]
    missing = np.maximum(0., frame.demand[:, None] - rate) / frame.demand[:, None]
    change = previous[:, None] != APS
    costs = -served + .8*missing + frame.penalty + 1.25*weight*change
    best = np.inf
    for table, slots in zip(costs, SLOTS[:end]):
        _, columns = linear_sum_assignment(table[:, slots])
        plan = slots[columns]
        total = table[USERS, plan].sum()
        if total < best:
            best, chosen = total, plan
    return chosen


def measure(seed, frames, policy, value=0.):
    prev = initial(seed)
    rates, moves, needs, relaxed = [], [], [], []
    for f in frames:
        if policy == 'load':
            current = greedy(f.signal)
        elif policy == 'hysteresis':
            current = hysteresis(f.signal, prev, value)
        elif policy in ('fixed', 'flex'):
            current = assign(f, prev, value, policy == 'flex')
        else:
            raise ValueError(policy)
        rates.append(service(f, current))
        moves.append(current != prev)
        needs.append(f.demand)
        relaxed.append(np.any(np.bincount(current, minlength=6) != 4))
        prev = current
    rates, needs = np.array(rates), np.array(needs)
    return dict(seed=seed, policy=policy, value=value, outage=np.mean(rates < needs),
                switch=np.mean(moves), p05=np.quantile(rates, .05, axis=1).mean(),
                served=np.mean(np.minimum(rates, needs).sum(1)/needs.sum(1)),
                unbalanced=np.mean(relaxed))
