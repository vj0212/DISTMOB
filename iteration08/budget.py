"""Compare switching penalties and a paced, hard per-journey allowance."""
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "iteration07"
sys.path.insert(0, str(PREV))
from mobility07 import estimates, measure  # noqa: E402
from network import initial  # noqa: E402
from control import SLOTS  # noqa: E402

SEEDS = range(1201, 1221)
METHODS = ("sine", "pinn", "plane")
STEPS, USERS = 240, 24
BUDGET = (STEPS * USERS * 2) // 100
HEADER = ("seed", "map", "start", "policy", "switches", "offered", "delivered", "dropped",
          "pending", "loss", "switch_rate", "delay_ms", "p95_ms", "jitter_ms")


def assign(missing, seed, weight, budget=None):
    """Keep full access points after each decision. Charge the initial rebalance."""
    if missing.shape != (STEPS, USERS, 6) or not np.isfinite(missing).all():
        raise ValueError("Expected 240 decision frames with 24 users and six access points")
    if budget is not None and (not isinstance(budget, int) or budget < 0):
        raise ValueError("Use a nonnegative integer switch allowance")
    slots = SLOTS[0]
    path = np.empty((STEPS + 1, USERS), dtype=int)
    path[0] = initial(seed)
    spent = 0
    # Express both policies in integer millionths. Duplicate slots often tie.
    # This prevents machine-level noise from deciding which device moves.
    units = 1_000_000
    tables = np.rint(1.8 * missing[:, :, slots] * units).astype(np.int64)
    penalty = round(1.25 * weight * units)
    for t, table in enumerate(tables):
        moved = path[t, :, None] != slots
        _, selection = linear_sum_assignment(table + penalty * moved)
        candidate = slots[selection]
        if budget is None:
            path[t + 1] = candidate
            continue
        count = int((path[t] != candidate).sum())
        if t == 0:
            if count > budget:
                # A minimum-switch assignment always exists if the budget allows it.
                _, selection = linear_sum_assignment(moved.astype(int))
                candidate = slots[selection]
                count = int((path[t] != candidate).sum())
            if count > budget:
                raise ValueError("Initial load balancing alone exceeds the switch budget")
            first = count
        # Unused allowance carries forward. Reject a whole proposal to preserve capacity.
        available = first + (budget - first) * t // (STEPS - 1)
        if spent + count <= available:
            path[t + 1] = candidate
            spent += count
        else:
            path[t + 1] = path[t]
    return path


def capped(missing, seed, weight, budget=BUDGET):
    return assign(missing, seed, weight, budget)


def simulate(seed):
    lock = json.loads((PREV / "results" / "lock.json").read_text())
    true, traffic, prepared = estimates(seed, False)
    rows = []
    for method, start, condition, missing in prepared:
        if condition != "clean" or method not in METHODS:
            continue
        weight = lock[method]["weight"]
        for label, policy in (("penalty", assign), ("capped", capped)):
            path = policy(missing, seed, weight)
            if not np.all(np.sort(path[1:], axis=1) == SLOTS[0]):
                raise ValueError("Unbalanced assignment")
            count = int((path[1:] != path[:-1]).sum())
            rows.append([seed, method, start, label, count, *measure(path, true, traffic)])
    return rows


def summarize(rows):
    expected = {(s, m, a, p) for s in SEEDS for m in METHODS
                for a in (range(3) if m != "plane" else [0]) for p in ("penalty", "capped")}
    seen = set()
    offered = {}
    by_group = {}
    for row in rows:
        if len(row) != len(HEADER):
            raise ValueError("Invalid result columns")
        s, m, a, p = int(row[0]), row[1], int(row[2]), row[3]
        key = s, m, a, p
        if key not in expected or key in seen:
            raise ValueError("Unknown or duplicate replay")
        seen.add(key)
        count, n, delivered, lost, pending = map(int, row[4:9])
        if (min(count, delivered, lost, pending) < 0 or n <= 0 or n != delivered + lost + pending
                or n != offered.setdefault(s, n) or count > STEPS * USERS
                or (p == "capped" and count > BUDGET)
                or not np.isclose(float(row[9]), lost/n, rtol=0, atol=1e-12)
                or not np.isclose(float(row[10]), count/(STEPS*USERS), rtol=0, atol=1e-12)):
            raise ValueError("Invalid packet or switch accounting")
        by_group.setdefault((m, p), []).append((count, lost / n))
    if seen != expected:
        raise ValueError("Incomplete comparison")
    summary = {}
    for (method, policy), values in sorted(by_group.items()):
        counts, loss = np.asarray(values).T
        summary[f"{method}_{policy}"] = {
            "runs": len(values), "over_budget": int(sum(counts > BUDGET)),
            "max_switches": int(max(counts)), "mean_loss_pct": round(float(np.mean(loss))*100, 5),
            "mean_switch_pct": round(float(np.mean(counts))/(STEPS*USERS)*100, 5),
        }
    return summary


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        records = [row for group in pool.map(simulate, SEEDS) for row in group]
    result = summarize(records)
    with (HERE / "journeys.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(HEADER)
        writer.writerows(records)
    (HERE / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
