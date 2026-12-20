# DISTMOB research record · 20 December 2026

Goal — determine whether forecasts improve mobility decisions beyond a strong analytical controller. Keep the communication model explainable, test each addition independently and extend the handbook as evidence accumulates.

1. [Equal airtime](../PROGRESS.md) exposed the weak-link allocation problem. The legacy baseline remains available.
2. [Switching cost](../iteration02/PROGRESS.md) selected fixed 0.10 under the previous motion convention and a 2% average switching budget. Its earlier 9.57% outage describes device-steps with insufficient service, not discarded packets.
3. **Packet service completed.** Based on ec90b1fcd664. No earlier files changed. Frozen six-policy replay on seeds 201–220, with interruption, finite queues, delays, jitter, per-device returns and severe shortfalls. Corrected wall direction. Tested co-channel interference separately. Nine unit tests passed. Two full runs reproduced all four result files byte for byte. Per-device conservation held across 11,520 device replays.

The 0.10 setting reduced mean overflow loss by 8.06 percentage points versus 1.15 in the primary comparison, but switches exceeded the earlier budget. The single-slot flexible option deserves further comparison. The largest sensitivity for fixed 0.10 came from unobserved interference. See [methods and evidence](README.md). Treat 201–220 as observed from now on.

## Next controlled work

- Establish a simple controller with causal interference observations. Vary offered channel occupancy and distinguish a stale measurement from a true forecast. Recheck switching cost and quotas on development journeys, then lock comparable switching budgets before new confirmation runs.
- Define Study 04 as a forecast test with persistence, analytical prediction and one small neural sequence model. Split complete journeys before making windows. Keep the optimizer fixed. Measure packet outcomes alongside forecast error and runtime.
- Add a physics constraint only for a diagnosed failure. Test a matched unconstrained model. Validate the radio and timing assumptions independently before any real-network claims. No DNN or PINN has been trained yet.
