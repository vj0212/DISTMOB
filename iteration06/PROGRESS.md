# DISTMOB research record • 20 December 2026

## Direction

Put the PINN at the center of sparse complex radio-field reconstruction. Use downstream mobility control to quantify practical effects. Retain physical and data-only baselines. The research question is when a measured channel supports the assumed wave equation and whether the map improves service at comparable switching rates.

## Completed

1. [Equal airtime](../PROGRESS.md) identified the weak-link allocation issue.
2. [Stability](../iteration02/PROGRESS.md) isolated switching costs and quotas.
3. [Packet service](../iteration03/PROGRESS.md) added FIFO loss, delay and channel stress.
4. [Forecasts](../iteration04/PROGRESS.md) separated prediction accuracy from assignment outcomes.
5. [Shortfall](../iteration05/PROGRESS.md) tested probability and residual learning. A fixed output offset alone showed no clear benefit.
6. [Wave reconstruction](README.md) added 2D and 3D Helmholtz PINNs with exact derivatives, a classical plane-wave solver, matched sine controls, sparse and noisy probes, stale location, mistaken wavenumber and geometry mismatch. The 2D equation failed on elevated sources. A separate multi-height test improved reconstruction. Classical plane waves remain competitive. Exact results and limits are in the [handbook](DISTMOB-Handbook.pdf), pages 29–35.

Started from 22270dcd8fec. Twelve tests passed. Main map CSV and numerical reports reproduced on a second run. A separate test reproduced the first complete 3D environment. Three independent ns-3 point-to-point cases verified packet counts and exposed timing quantization. The survey reader rejects shared fit/test coordinates. No measured channel validation yet. Seeds 801–820 and 901–920 are now observed.

## Next

1. Validate spatial phase coherence and the plane approximation on a measured narrowband channel before fitting. If only power is available, keep the task explicitly power-based and avoid applying the complex Helmholtz equation to log power.
2. Compare switching-budget-matched controllers on fresh environments. Retain plane-wave ridge, data-only and the position-matched true-map reference. Include repeated initializations, noisy positioning and survey cost. Separate offline fitting from embedded inference timing.
3. Make the map interactive once the inputs are established. Show measured points, the field estimates, uncertainty, receiver route, chosen AP and observed service. Preserve negative findings. Keep real surveys distinct from synthetic replay.
