# DISTMOB research log

**Goal** — Find out whether forecasting wireless conditions helps moving devices stay connected without sacrificing service to users with weaker links. Connect RCSE communications concepts to deep learning through experiments with measurable outcomes.

Read the [research handbook](docs/DISTMOB-Handbook.pdf) or its [editable source](docs/handbook.md). Update both and append a dated entry here with every iteration. Record assumptions, evidence, failures, open questions and the next controlled experiment. Add a dependency only when a specific experiment needs it.

## Starting point — f9fb6eea72d3

The original study implements 11 controllers, frozen synthetic traces, paired tests and ablations. Its proportional allocation gives one user all AP capacity even on a very weak positive link. Historical results remain under the legacy model. This is the baseline for comparison.

## 01 — 20 December 2026 — Equal airtime and sensitivity to the service rule

**Done.** Added an opt-in scheduler in distmob/config.py and distmob/simulator.py. Give each device an equal turn, cap its rate during that turn, and leave unused service idle. The same sharing assumption applies to estimated and evaluated rates. The global planner retains its own imperfect radio parameters. The greedy controller counts the joining device. No dependencies added.

**Evidence.** [60 runs](results/iteration01/comparison.csv) across seeds 11–20. Two executions matched exactly on the original columns. The second added a counterfactual replay. In legacy scoring Stable-global had 18.27% outage versus Load-aware at 32.01%. With equal airtime those figures were 32.16% and 15.28%. Switch rates were 0.14% and 36.95% under equal airtime. Keeping the original Stable-global decisions and changing only scoring gave 36.90% outage. Treat controller ranking as model-sensitive. No measured switching interruption or real network validation yet.

**Verification.** Five new unittest cases passed. Eight existing functions passed when called directly. Compared every recorded metric against the starting code for 11 policies on seed 63, 8 users, 3 APs and 10 steps with identical results in legacy mode. Full historical benchmark regeneration remains outside this check.

Run from the repository root after installing requirements.txt.

```sh
python -m unittest discover -s tests -p test_airtime.py
python -m scripts.compare_service
python -m scripts.build_handbook
```

The comparison writes only the iteration CSV. To regenerate the handbook, update the Markdown tables from the CSV first. Each top-level heading starts a page. The renderer handles headings, plain paragraphs, tables, indented equations and quotes.

## Next experiments in order

1. **02 — Stability cost.** Keep the equal-airtime evaluator and AP quotas fixed. Sweep only global_switch_weight including zero and the 1.15 default. Compare outage, switch rate and P05 against Load-aware and a hysteresis baseline. Use development seeds for selection and fresh held-out seeds for confirmation. Then isolate the effect of quotas.
2. **03 — Communications.** Introduce switching interruption and queue accounting with explicit time units. Validate arrivals, delivered data, drops and backlog conservation. Check signal and interference assumptions against independent traces or a reference simulator before claiming realism.
3. **04 — Forecasting.** Freeze a causal prediction task. Split by complete journeys before windowing. Compare persistence and the analytical predictor against a small neural sequence model on unseen traces. Keep the downstream controller fixed. Measure forecast error and decision outcomes separately.
4. **05 — Physics-informed learning.** Only introduce a constraint or learned residual for a diagnosed error. Compare to the same unconstrained model with matched training budgets. Document negative results. No PINN claim without a clearly defined governing equation and training residual.
5. **06 — Validation and communication.** Check robustness and runtime, publish reproducible evidence and extend the plain-language explanation. Add interactive views only for decisions a static comparison cannot explain.
