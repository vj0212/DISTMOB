# Study 08 | What does a hard handover limit cost?

A robot has to switch access points as it moves. A penalty can discourage switching, yet an individual journey can still exceed the limit. This experiment tests a controller that can refuse a switch even when the alternative link looks better.

[Protocol](protocol.md) · [Controller](budget.py) · [All 280 replay rows](journeys.csv) · [Summary](summary.json) · [Tests](test_budget.py)

## Averages hide violations

Across 60 PINN replays, the original controller averaged **1.9696% switches**. It still exceeded the 2% allowance on **28 journeys**. With the hard limit, all 60 stayed within budget. Mean packet loss increased from **2.124% to 2.370%**, about 2.5 extra dropped packets per thousand offered.

| Radio map | Replays per policy | Over limit, penalty | Over limit, capped | Mean loss, penalty | Mean loss, capped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Data-only network | 60 | 30 | 0 | 3.765% | 3.768% |
| Physics-informed network | 60 | 28 | 0 | 2.124% | 2.370% |
| Plane waves | 20 | 9 | 0 | 2.139% | 2.450% |

Twenty fresh simulated environments use seeds 1201 through 1220. Each neural method has three initialisations per environment. The plane-wave method is deterministic. Within each pair the map, traffic, trajectories and [penalty settings](../iteration07/results/lock.json) stay fixed. The three initialisations share an environment, so 60 runs represent 20 environments.

## How the rule works

The network makes 240 decisions for 24 devices. Two per cent of 5,760 is 115.2, so the controller can make at most **115 changes** over a journey, including initial load balancing.

The first assignment fills four slots at each of six access points. The controller releases the remaining budget evenly, carrying unused capacity forward. A proposal that costs too many changes leaves the previous assignment in place. This preserves capacity but can delay a useful move. A short interval can still contain many switches.

The two physics-based methods are close. These descriptive results do not establish a winner between them. A next experiment could admit a feasible subset of moves instead of deferring a whole proposal.

## Reproduce

From a full checkout, use Python 3.12 and run the following in this directory.

```bash
python -m pip install -r ../iteration03/requirements.txt
python -m unittest -v test_budget
# Optional full simulation. Rewrites journeys.csv and summary.json.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python budget.py
python -m unittest -v test_budget
```

On PowerShell, set `$env:OPENBLAS_NUM_THREADS = "1"` and `$env:OMP_NUM_THREADS = "1"` before `python budget.py`. The offline demo and handbook illustrate [Study 07](../iteration07/README.md), with a different set of seeds.
