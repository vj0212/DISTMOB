"""FIFO packet accounting for multiple independent links on a common clock."""
import numpy as np

TICK_MS = 10
PACKET_BITS = 12000
BUFFER = 64


def arrivals(demand):
    """Convert Mbps to whole packets, carrying fractional demand across ticks."""
    bits = np.repeat(demand, 10, axis=0) * (1000*TICK_MS)
    total = np.floor(np.cumsum(bits, axis=0)/PACKET_BITS).astype(int)
    return np.diff(total, axis=0, prepend=0)


def fifo(offered, capacity, limit=BUFFER):
    """Arrays indexed by tick and link. Capacity is integer bits per tick.

    Tail drop at tick start. The head retains progress through interruptions.
    Each partly served packet still occupies one buffer slot.
    """
    if offered.shape != capacity.shape or limit < 1 or np.any(capacity < 0) or np.any(offered < 0):
        raise ValueError('invalid queue inputs')
    if any(a.dtype.kind != 'i' for a in (offered, capacity)):
        raise TypeError('use signed integer packet counts and bits')
    queued = np.zeros(offered.shape[1], dtype=np.int64)
    partial = np.zeros_like(queued)
    accepted = np.empty_like(offered, dtype=np.int64)
    sent = np.empty_like(accepted)
    for t, incoming in enumerate(offered):
        accepted[t] = np.minimum(incoming, limit - queued)
        queued += accepted[t]
        progress = np.minimum(queued * PACKET_BITS, partial + capacity[t])
        sent[t], partial = np.divmod(progress, PACKET_BITS)
        queued -= sent[t]
    dropped = offered.sum(0) - accepted.sum(0)
    if not np.array_equal(offered.sum(0), dropped + sent.sum(0) + queued):
        raise ArithmeticError('per-device packet accounting failed')
    return accepted, sent, dropped, queued


def delays(accepted, sent):
    """Match each delivered packet to its FIFO admission, per device."""
    ticks = np.arange(len(sent))
    samples, changes = [], []
    for a, b in zip(accepted.T, sent.T):
        finish = np.repeat(ticks + 1, b)
        elapsed = (finish - np.repeat(ticks, a)[:len(finish)]) * TICK_MS
        samples.append(elapsed)
        changes.append(abs(np.diff(elapsed)))
    wait, jitter = np.concatenate(samples), np.concatenate(changes)
    if not len(wait):
        return np.nan, np.nan, np.nan
    return wait.mean(), np.percentile(wait, 95), jitter.mean() if len(jitter) else np.nan
