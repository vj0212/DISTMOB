# DISTMOB • Study 02

**How often should a moving phone change access points?** Staying attached too long can leave a phone with too little service. Moving at every opportunity can disrupt a call. This independent simulator measures the first problem and counts how often the second could arise.

Read the [11-page research handbook](DISTMOB-Handbook.pdf) for the worked example, chart and methods. Study 02 starts on page 7. The [research log](PROGRESS.md) records the next experiment.

## Decision

Carry the fixed four-device planner at weight 0.10 into the next experiment. The weight is the price the optimizer assigns to moving. It has no time unit. We selected it on ten development journeys using a 2% average switching budget, an assumption for this study.

| Controller on 30 fresh journeys | Unmet demand events | Switching | P05 Mbps | Demand served |
|---|---:|---:|---:|---:|
| Original weight 1.15 | 28.53% | 0.15% | 1.98 | 87.94% |
| No switching charge | 8.95% | 5.69% | 3.96 | 97.79% |
| **Selected weight 0.10** | **9.57%** | **1.72%** | **3.84** | **97.60%** |
| One slot transfer allowed, 0.10 | 9.73% | 2.63% | 3.90 | 98.07% |
| Load-aware | 13.95% | 37.03% | 4.36 | 97.22% |
| Hysteresis 1.8 dB | 52.20% | 9.61% | 2.45 | 77.57% |
| Hysteresis 9 dB | 45.53% | 1.97% | 2.64 | 82.55% |

A device-step counts as an unmet demand event whenever service falls short, even slightly. P05 averages each step's fifth percentile of available rates. Switching includes the first change from initialization. Five of the selected planner's journeys exceeded 2%. The primary paired reduction in outage was 18.96 percentage points (95% interval 17.87 to 20.04). Load-aware provided better P05, and allowing a slot transfer served a larger fraction of demand. The chosen operating point trades these benefits for fewer switches.

## Reproduce

Run inside this directory with Python 3.12. NumPy handles arrays and random traces, SciPy solves assignments and provides the t quantile, and Matplotlib renders the PDF. The simulator imports no previous implementation. The optional check reads an earlier results file.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python experiment.py
python analysis.py
python book.py
python check_reference.py ../results/iteration01/comparison.csv
```

The experiment overwrites the study CSVs and selection file. Analysis rebuilds the summary. The book uses history.md as an archived chapter and chapter.md as the current source. Its chart, outcome table and intervals come from the data. Review the surrounding prose if changing the experiment.

## Evidence and limits

- [network.py](network.py) produces observations independent of decisions. [control.py](control.py) contains the controllers, common evaluator and quota search.
- [Development results](results/development.csv) cover 12 weights and 13 signal margins on seeds 11–20. [Selection](results/selection.json) is written before the [confirmation runs](results/confirmation.csv) on seeds 101–130. Numeric values denote weights for planners, dB margins for hysteresis and a placeholder zero for Load-aware.
- [Summary](results/summary.json) reports fractions except for P05 in Mbps. Interval triples are lower bound, estimate and upper bound for selected minus comparison, paired by seed. Unbalanced means the share of steps outside the four-per-AP allocation. Secondary intervals are exploratory.
- The fixed scenario uses 24 devices, six APs and 240 steps per journey. The limited quota experiment recomputes each assignment over 31 possibilities. It does not establish the value of fully flexible scheduling.
- The channel model is synthetic and ignores switching downtime, queues and co-channel interference. The study does not measure packet loss or prove a gain from forecasting. See the handbook for the boundary-motion assumption.
