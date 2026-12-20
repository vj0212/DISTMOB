# DISTMOB research log · 20 December 2026

Goal — establish when wireless forecasts improve service beyond simpler controllers. Keep plain-language and mathematical explanations together. Report failures and uncertainty. Introduce a dependency only for a concrete capability.

## Completed

1. [Airtime](../PROGRESS.md) bounded service by the actual link.
2. [Switching cost](../iteration02/PROGRESS.md) exposed a stability trade-off.
3. [Packet service](../iteration03/PROGRESS.md) measured queue loss, delay and interference sensitivity.
4. [Forecasts](../iteration04/PROGRESS.md) showed that smaller rate errors can coexist with worse packet delivery.
5. **Risk and severity** began at 9651f60a5bee. Trained 12 paired networks. Compared mean speed, expected missing demand, probability calibration and additive physical corrections. The original comparison was sensitive to switching weights. A separate exploratory comparison on fresh journeys gave direct gap a modest advantage over the two-state gap baseline. No clear residual advantage. Keep the two-state comparison, the reactive rule and direct gap. See the [handbook](DISTMOB-Handbook.pdf) and [results](README.md).

All 12 tests passed. Repeated training and replay reproduced all 26 result artifacts byte for byte, including the follow-up outputs. All prior study files remain unchanged. Seeds 501–516, 521–524, 531–536, 601–620 and 701–720 are now observed. The results cover simulation only.

## Next study

Prioritize independent validation. Check which quantities a real trace or an independent simulator can actually supply before choosing an integration. Validate movement, timing and measured service separately. If counterfactual AP measurements are missing, limit claims to observable quantities and label any synthetic replay. Freeze fresh journeys, benchmark inference and decision latency on the intended platform and compare packet outcomes under noisy or delayed surveys. Preserve a no-learning control. No classical PINN claim without a defensible governing equation.
