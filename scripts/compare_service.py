"""Run from repository root with python -m scripts.compare_service."""
import csv
from dataclasses import replace
from pathlib import Path

import numpy as np

from distmob import DistMobSim, SimConfig, generate_trace

OUT = Path(__file__).resolve().parents[1] / "results" / "iteration01"


def compare():
    for seed in range(11, 21):
        base = SimConfig(seed=seed)
        trace = generate_trace(base, seed=seed, steps=base.steps)
        for model in ("legacy", "equal_airtime"):
            cfg = replace(base, service_model=model)
            for policy in ("rssi", "load_aware", "stable_global"):
                sim = DistMobSim(cfg, trace_data=trace, policy_seed=20000 + seed)
                m = sim.run(policy, steps=cfg.steps)
                # Replay the exact same decisions with the other evaluator.
                other = "equal_airtime" if model == "legacy" else "legacy"
                replay = DistMobSim(replace(cfg, service_model=other), trace_data=trace)
                outages = []
                for t, assoc in enumerate(m["user_assoc"]):
                    replay._load_trace_step(t)
                    _, outage, _, _ = replay.evaluate_assignments(assoc, trace["demand"][t])
                    outages.append(outage)
                yield [seed, model, policy, m["mean_outage_rate"],
                       m["mean_served_demand_fraction"], m["mean_p05_throughput"],
                       m["mean_handover_rate"], m["mean_jain"], np.mean(outages)]


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    rows = list(compare())
    with (OUT / "comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["seed", "model", "policy", "outage", "served", "p05_mbps",
                         "handover", "jain", "other_evaluator_outage"])
        writer.writerows(rows)
