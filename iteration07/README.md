# Study 07 | How much switching buys the improvement?

**21 December 2026.** [Offline replay](../DISTMOB.html) · [Short report](DISTMOB-Brief.pdf) · [Complete handbook, new material on pages 36–39](DISTMOB-Handbook.pdf) · [Research record](PROGRESS.md)

## Reproduce the study

Use Python 3.12 in a full checkout. Start in the repository root. Earlier simulation modules and checked-in Study 06 results are inputs. No downloads of field data or external simulators are required. The numerical stack is unchanged.

```sh
cd iteration07
python -m pip install -r ../iteration03/requirements.txt
export OPENBLAS_NUM_THREADS=1
python mobility07.py
python export.py
python -m unittest -v
python publish.py
```

For PowerShell use `$env:OPENBLAS_NUM_THREADS = "1"` in place of the export line. The first two scripts overwrite study tables and the root HTML respectively. Tests can run on the committed files alone with the Python dependencies above. The publisher rebuilds the historical chapters, brief and PNG. When changing the protocol, review prose and expected events in addition to regenerating numbers. Numerical rounding may vary by platform.

## Experiment design

Read [the protocol](protocol.md) before the [runner](mobility07.py). Each survey has 24 positions and six complex observations per position, or 144 complex labels. This is local interpolation. Every new field needs its own survey and fit. Study 06 supplies the [wave solver](../iteration06/field.py) and [reflecting trajectories](../iteration06/experiment.py). Source locations are hidden from the estimators. The matched sine network uses the same 96 hidden units, random initial weights, observations and optimizer as the PINN. The residual weight changes from zero to one. The classical solver uses 64 directions. The reference knows the field, with the same observation lag as its competitors.

The controller sees the current reported position and demand. Each candidate full rate R becomes R/4 after sharing. The [assignment solver](../iteration05/replay.py) minimizes summed costs of 1.8 × max(0, 1 − R/(4 × demand)) plus 1.25 × weight for each switch. A random initial association can be uneven. Each subsequent assignment fills four slots per AP. Switching from the initial state counts. Actual service uses the next position, with 20 ms removed on a switch. For each of 240 decisions, ten 10 ms ticks feed 12,000-bit packets to a [64-packet FIFO](../iteration03/packets.py). Each trial has 5,760 receiver decisions.

## Read the records

- [Development](results/development.csv) contains each seed, method, initialization, cost and switching fraction. [Locked costs](results/lock.json) record the nearest feasible mean to 1.9% after refinement. This tunes a penalty without guaranteeing a quota.
- [Confirmation](results/confirmation.csv) contains 480 rows. Each of 20 seeds has eight fits (three starts for each network and two deterministic controls) under three scenarios. Clean and noisy use locked costs. Common uses 0.55 for all maps and clean reports. Noise affects the controller's position only. Rows share routes and traffic within each seed.
- Offered, delivered, dropped and pending are packet counts. Loss is dropped/offered. Switch is changes/device-decisions. Mean and p95 describe delivered packet delay in ms. Jitter summarizes consecutive delay changes. [Summary](results/summary.json) averages trial metrics, including trial p95 values, without pooling packets. The 95% t intervals use 20 paired seed differences after averaging restarts. Negative PINN-minus-control loss favours the PINN. The clean PINN-minus-sine comparison is primary.

| Condition | Sine loss / switches | PINN loss / switches | Plane loss / switches | Reference loss / switches |
|---|---:|---:|---:|---:|
| Clean | 3.505 / 1.982 | 2.067 / 2.093 | 1.918 / 2.068 | 1.597 / 2.156 |
| Noisy location | 3.421 / 2.423 | 1.948 / 2.509 | 1.821 / 2.542 | 1.511 / 2.648 |
| Shared cost | 2.717 / 3.664 | 1.120 / 3.113 | 0.986 / 3.234 | 0.718 / 3.077 |

All table entries are percentages. The clean comparison includes differences in controller penalty and achieved switching. The shared-cost control isolates the change of map at one common penalty. Noisy locations increased switching, so a lower loss there does not establish that adding noise helps. PINN minus plane loss was +0.149 percentage points (exploratory 95% interval −0.013 to +0.311). For a practical choice under these assumptions, benchmark plane waves first.

## Offline replay and verification

[Exporter](export.py) rebuilds seed 1101, start zero, verifies all nine recorded metrics per method and embeds compressed arrays in the [template](viewer.html.in). Positions are rounded to 0.008 wavelengths, grids to 0.1 Mbps and receiver rates to 0.025 Mbps. Capacity includes pauses, and queue counts are end-of-step values. Counters use exact events. Training spread is the population standard deviation of three rate grids. It cannot detect shared bias. A change of method can select a different AP. The evidence selector changes the table only.

The single HTML file needs a browser with gzip DecompressionStream. Optional browser regression checks require Playwright and Chromium on a development machine only. Run `python -m pip install playwright`, `python -m playwright install chromium` and `python check_demo.py`. To use an existing Chromium binary set CHROMIUM_PATH. The script checks offline loading, navigation and controls at 375 and 1340 pixel widths.

## Standalone rate estimator

Use `python portable.py` with Linux and g++ to regenerate [parameters](edge/parameters.hpp) from Study 06 map 801, compile the [verification wrapper](edge/verify.cpp) and update [host measurements](results/portable.json) before publishing. A C++17 program only needs both headers.

```cpp
#include "edge/radio.hpp"
int main() {
    float mbps[6];
    distmob::rates(0.1f, -0.2f, mbps);
    return mbps[0] >= 0 && mbps[0] <= 24 ? 0 : 1;
}
```

Inputs are centered coordinates in wavelengths within the fitted square. Outputs are full rates before airtime sharing. Map 801 differs from the interactive map. The 5,760 bytes cover float weights only. The host test checks 41 × 41 × 6 rates against Python at a tolerance of 0.001 Mbps. It times 1,000 calls after 50 warmups, each covering 24 positions with six outputs each. Host timings include the Python call boundary. No microcontroller, battery, radio, training or scheduling performance is inferred.

## Scope

The synthetic study is complete. No real measurements were used. A spatially phase-aligned survey would test the field separately from the controller. See [survey format and calibration limits](../iteration06/README.md#what-a-measured-test-would-require). A power-only survey cannot supply the missing complex phase. A hard switch limit requires a constrained assignment test with fresh seeds.
