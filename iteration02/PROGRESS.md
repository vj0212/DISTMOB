# DISTMOB continuity log

**Purpose.** Test whether predictive mobility control can preserve wireless service without excessive handovers. Connect RCSE communications and deep learning through controlled comparisons. Maintain a plain-language explanation, technical methods, per-journey evidence and a cumulative PDF with every iteration. Require an experimental reason for each dependency.

## 01 • Equal airtime • Completed

[Original log](../PROGRESS.md) and [results](../results/iteration01/comparison.csv). The proportional model could give a weak lone device full AP capacity. Equal airtime exposed a reversal in controller ranking. The next question was whether switching cost or rigid quotas drove poor service. The original files remain intact.

## 02 • 20 December 2026 • Completed

Built an independent engine against reference revision 6e462dfb27e7. Scope covers the policies needed for this study. It does not port unrelated controllers. The optional CSV check matched 80 historical values within 1e-10. Eight tests passed. Repeated the complete 250 development and 210 confirmation runs twice with byte-identical CSV, selection and summary files.

The 0.10 weight improved outage over 1.15 in all 30 confirmation journeys. A one-slot quota relaxation at the same weight gave no clear outage gain and exceeded the switching budget on every journey. Its higher served fraction warrants retaining it for comparison. An AP-only risk term is constant across fixed-count feasible plans. Avoid training a model solely to predict an additive penalty that cannot change decisions.

The selected fixed planner is the next reference. See [results and limitations](README.md) and [handbook](DISTMOB-Handbook.pdf). Seeds 101–130 are now observed. Reserve new journeys for future confirmation.

## 03 • Next • Communication costs

Define a step duration and model explicit interruption, arrivals, queueing and drops. Check data conservation per device and zero-delay behaviour before comparing controllers. Validate the boundary motion and investigate interference separately. Freeze assumptions before inspecting new confirmation seeds. Compare weight 0.10 with the original, zero, greedy and hysteresis controls. Count repeated handovers and severe shortfalls per device.

## 04–06 • Planned

Define a causal forecasting task and split complete journeys before windowing. Compare persistence and analytical predictors with a small neural model using the same downstream controller. Only add physics constraints for diagnosed errors and compare against an unconstrained counterpart. Validate independently, report compute cost and update the cumulative handbook. No neural training or real network validation has taken place yet.
