"""Decision rules and paired journey measurements."""
import numpy as np
from scipy.optimize import linear_sum_assignment

from network import USERS, APS, full_rate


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


