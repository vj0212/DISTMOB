# DISTMOB · Study 04

**Can a better forecast save more packets?** On fresh simulated journeys with familiar interference, repeating the latest measured link rate gave the lowest mean packet loss. The neural and analytical forecasts had smaller root mean squared errors. That improvement did not translate into fewer dropped packets.

Read the [22-page handbook](DISTMOB-Handbook.pdf) from page 17, the [experiment protocol](protocol.md) and the [continuity log](PROGRESS.md).

## Evidence

Mean outcomes across 20 confirmation seeds, with light and heavy interference weighted equally. All five methods used four slots per AP and a switching weight of 0.60.

| Method | Full-slot RMSE (Mbps) | Packet loss | Switching | Mean completed delay | Median forecast time |
|---|---:|---:|---:|---:|---:|
| Ignore interference | 7.94 | 18.27% | 0.84% | 109.5 ms | 9.3 µs |
| One extra step stale | 5.41 | 11.66% | 1.61% | 78.4 ms | 27.5 µs |
| Latest observation | 4.04 | **11.07%** | 1.65% | 76.1 ms | 27.4 µs |
| Markov expectation | 3.91 | 11.72% | 1.42% | 79.0 ms | 33.0 µs |
| Neural window model | 3.91 | 11.92% | 1.41% | 79.8 ms | 75.8 µs |

The primary paired neural minus Markov loss difference was +0.197 percentage points (95% t interval −0.010 to +0.404). The data do not establish neural superiority or equivalence. Intervals treat each seed as one independent unit. Other contrasts are exploratory. Forecast timings cover 144 links per call on this host, excluding radio surveys and optimization.

On the faster unseen pattern the neural method lost 9.90% against Markov's 11.48% but switched more. Reactive had the lowest loss at 8.84% with switching just over the 2% target. Among methods below the target, stale recorded the lowest loss (9.41%). Changing both occupancy and memory limits attribution.

## How to reproduce

From this folder in a full checkout, use Python 3.12 and the existing dependencies. The scripts read earlier simulation and handbook code in the sibling study directories. No earlier project file is overwritten.

```sh
python -m pip install -r ../iteration03/requirements.txt
export OPENBLAS_NUM_THREADS=1
python forecast.py
python evaluate.py
python evidence.py
python -m unittest -v
python make_book.py
```

On PowerShell use `$env:OPENBLAS_NUM_THREADS = "1"` in place of the export line. These commands regenerate the local checkpoint and results. Timing varies. Tables and plots use generated results. Check narrative figures after a protocol change.

## Implementation and artifacts

- [forecast.py](forecast.py) generates observations, trains the NumPy network and saves [weights](results/model.npz) with the lowest [validation RMSE](results/learning.csv). For inference use `predict(obs, scene, "neural", load_model())` on at least eight surveys shaped (time, 24, 6, 3). Output j predicts the frame after survey j+7. Features are candidate SNR in dB, potential partner SNR in dB and current partner activity (0 or 1).
- [evaluate.py](evaluate.py) runs a [development sweep](results/development.csv), writes the [selection](results/lock.json), checks [quota flexibility](results/quota.csv) and then evaluates [fresh journeys](results/confirmation.csv). Common and matched rows share computations when weights coincide. Matched means nearest development switching rate at or below 2% on the grid. It does not guarantee equal realized rates.
- [evidence.py](evidence.py) audits completeness and packet totals and calculates [paired results](results/summary.json). Loss and switch are fractions. Pending counts unfinished packets per journey. P95 and jitter include completed packets only. The [timing file](results/timings.json) records 1,000 single-decision calls per method.
- [test_forecast.py](test_forecast.py) covers split isolation, window alignment, future perturbations, Markov probabilities, numerical gradients, settings, packet accounting and the full output grid. [make_book.py](make_book.py) renders the [new chapter](chapter.md) alongside the earlier studies.

## Limits

The optimizer sees demand one step late and uses no future information. Full counterfactual surveys of all links, external activity independent of assignments, a known Markov transition law for the analytical model and a synthetic equal-airtime scheduler are simplifying assumptions. The experiment uses one neural initialization. It does not validate deployment, a general architecture ranking or a physics-informed loss. Study 03 used different channel conditions and timing.
