# DISTMOB · Study 05

**Will a phone get enough service, and how much will it miss?** A link offering 6 Mbps half the time and nothing otherwise averages 3 Mbps. A caller needing 3 Mbps still falls short half the time. This study compares forecasts of average speed with estimates of the missing fraction of demand.

Read the [28-page research handbook](DISTMOB-Handbook.pdf) from page 23, the [original protocol](protocol.md), [follow-up design](followup.md) and [research log](PROGRESS.md).

## Main finding

Keep the neural direct-gap model as a candidate and the two-state gap rule as a simple benchmark. The evidence does not establish an advantage for adding the physics-based estimate back to the neural output. Both neural designs already receive the same physical features. This is a test of residual learning, with no claim of a differential-equation PINN.

### Original experiment

We selected weights separately on development journeys with a mean 2% switching budget. On 20 fresh seeds averaged across light and heavy activity, residual gap lost **0.849 percentage points more** than direct gap (paired 95% interval +0.757 to +0.941). Switching differed at 1.795% versus 2.050%. The direct model missed the budget. At a common cost of 0.60 the difference narrowed to +0.058 points (−0.087 to +0.204). A common price per switch does not produce equal switch rates. Every selected policy exceeded 2% under the fast activity shift.

### Exploratory follow-up

We kept the original models, refined the cost grid using development seeds, targeted 1.90% switching and evaluated 20 additional seeds. The rates are close but not identical.

| Method | Overflow loss | Switch rate | Mean completed delay |
|---|---:|---:|---:|
| Latest observation | 9.478% | 1.875% | 70.4 ms |
| Two-state expected gap | 9.147% | 1.899% | 69.1 ms |
| Neural direct gap | 8.893% | 1.909% | 66.9 ms |
| Neural residual gap | 9.008% | 1.878% | 67.4 ms |

Direct gap reduced loss against two-state gap by 0.254 percentage points (95% interval 0.090 to 0.418). It won on 16 of 20 paired seeds. The residual minus direct difference was +0.115 points (−0.007 to +0.237). Secondary intervals are exploratory and unadjusted for multiple comparisons. The unit of inference is a whole journey seed after averaging conditions and restarts.

## What was implemented

- [Learning](learning.py) fits two activity transition probabilities from training flags and derives quiet/busy service from the inherited channel equations. All neural variants use the same ordered surveys, demand and three physical estimates. Two targets (normalized rate or fractional gap) cross two output designs (direct or additive correction). Each network also estimates the probability of failing to satisfy current demand next step. The probability output is diagnostic. Only the predicted gap, or a gap derived from rate, enters the solver.
- [Decision replay](replay.py) applies the equivalent Study 04 fixed-quota objective. It preserves the 100 ms decision delay, four slots per AP, 20 ms interruption, finite FIFO and actual future traffic. Neural starts 7, 42 and 91 are independent policies with shared development weights per design. The table averages outcomes. It does not represent an ensemble or a cherry-picked checkpoint.
- [Audit](audit.py) checks pairing, weight locks and conservation. [Calibration bins](results/calibration.csv) pool all candidate links within a scene. Brier scores measure probability error. ECE weights ten absolute calibration gaps by count. Correlated links and repeated model starts are not independent journeys.
- [Follow-up](followup.py) keeps the initial evidence intact. [Fresh results](results/fresh.json) and [per-run records](results/fresh.csv) can be checked against the [refined lock](results/fine_lock.json).

## Reproduction

Use Python 3.12 inside iteration05 in a full checkout. The earlier studies supply the simulator, numerical routines, pinned dependencies and historical handbook chapters. No additional library is required.

```sh
python -m pip install -r ../iteration03/requirements.txt
export OPENBLAS_NUM_THREADS=1
python learning.py
python replay.py
python audit.py
python followup.py
python -m unittest -v
python build.py
```

On PowerShell use `$env:OPENBLAS_NUM_THREADS = "1"` instead of the export line. These commands regenerate this study's local outputs. Recheck chapter prose if changing the protocol. Model files in [results](results) are named by design and start. Each NPZ stores three weight and bias pairs. Use `learning.model("direct_gap", 42)` to load one example. For inference pass only observed frames to design and infer. For a history ending at t the last prediction concerns t+1.

Study files include [validation curves](results/validation.csv), [development switch counts](results/development.csv), [locked weights](results/selection.csv), [summary](results/summary.json) and scenario rows for [light](results/light.csv), [heavy](results/heavy.csv) and [fast](results/fast.csv). Fractions are stored on a 0–1 scale except contrasts marked pp. Training and validation each alternate light and heavy activity. Probabilities refer to missing current demand before interruption, not packet drop probabilities.

This remains a synthetic study with complete radio surveys, externally generated channel occupancy and a single topology. Queue backlog, measurement errors and hardware costs are absent from the decision inputs. No operational deployment or real-world gain is implied.
