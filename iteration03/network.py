"""Independent 24-device, six-AP reference scenario. Rates in Mbps."""
from dataclasses import dataclass

import numpy as np

USERS = np.arange(24)
APS = np.arange(6)
SITES = np.array([(x, y) for y in (19.2, 100.8) for x in (19.2, 60., 100.8)])
BIAS = np.linspace(.16, -.16, 6)


@dataclass(frozen=True)
class Frame:
    signal: np.ndarray
    demand: np.ndarray
    predicted: np.ndarray
    penalty: np.ndarray


def fold(x):
    offset = x % 240
    return np.minimum(offset, 240 - offset)


def full_rate(db, scale=8.):
    return np.minimum(24., scale * np.logaddexp(0., db * np.log(10) / 10) / np.log(2))


def distances(x):
    return np.linalg.norm(x[:, None] - SITES, axis=2)


def advance(pos, velocity):
    """Reflect both coordinates and velocity, including exact wall contacts."""
    raw = pos + velocity
    phase = raw % 240
    direction = np.where(phase < 120, 1, -1)
    v = velocity * direction
    v = np.where(phase == 0, abs(v), np.where(phase == 120, -abs(v), v))
    return fold(raw), v


def journey(seed, steps=240, reflect=True):
    """Advance the synthetic environment once per observation, without policy feedback."""
    rng = np.random.default_rng(seed)
    pos = rng.uniform(14.4, 105.6, (24, 2))
    angle = rng.uniform(0, 2*np.pi, 24)
    velocity = np.column_stack((np.cos(angle), np.sin(angle))) * rng.uniform(.35, 2.3, (24, 1))
    base = rng.uniform(1.8, 5., 24)
    loss = smooth = variation = np.zeros(6)
    burst = 0.
    for t in range(steps):
        cycle = .85*np.sin(2*np.pi*(t/120.) + USERS*.31)
        demand = np.clip(base + cycle + (t//90)%2 + .18*np.cos(USERS*.7), 1, 7)
        if rng.random() < .06:
            burst = rng.uniform(4, 9) * rng.choice([-1., 1.])
        burst *= .93
        new = .90*loss + rng.normal(0, 2.10, 6) + .08*burst
        if rng.random() < .045:
            j = rng.integers(6)
            new[j] += rng.uniform(6, 11) * rng.choice([-1., 1.])
        new = new.clip(-15, 15)
        variation = .18*abs(new-loss) + .82*variation
        loss = new
        smooth = .76*smooth + .24*loss
        signal = 40 - 18*np.log10(1 + distances(pos)) + BIAS - loss

        # Six-step proxy uses only current and historical observations.
        future = fold(pos + 6*velocity)
        if not reflect:
            future = pos
            for _ in range(6):
                future = fold(future + velocity)
        d = distances(future)
        predicted_loss = smooth*.9**6 + .08*burst*.9**5
        predicted = full_rate(40 - 18*np.log10(1+d)*(2.60/2.35) + BIAS
                              - 1.20 - predicted_loss, 7.6)
        risk = abs(smooth) + .7*variation + .12*abs(burst)
        mobility = np.linalg.norm(velocity, axis=1)[:, None]/2.3 * d/120
        yield Frame(signal, demand, predicted, .15*risk + .03*mobility)

        velocity += .09*rng.normal(0, .18, (24, 2))
        speed = np.linalg.norm(velocity, axis=1, keepdims=True)
        velocity = velocity / np.maximum(speed, 1e-9) * np.minimum(speed, 2.3)
        if reflect:
            pos, velocity = advance(pos, velocity)
        else:
            pos = fold(pos + velocity)


def initial(seed):
    # Match the reference policy RNG after position, angle, speed and demand draws.
    rng = np.random.default_rng(seed + 20000)
    rng.random(24*5)
    return rng.integers(6, size=24)


def service(frame, assignment):
    counts = np.bincount(assignment, minlength=6)
    return full_rate(frame.signal[USERS, assignment]) / counts[assignment]
