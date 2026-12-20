# DISTMOB • Sparse radio maps for mobility control

**Can a robot anticipate a weak connection from a small survey?** A physics-informed neural network (PINN) reconstructs complex radio fields at unmeasured positions. The controller uses those maps to choose access points. The packet simulator measures what receivers actually get. See the [35-page handbook](DISTMOB-Handbook.pdf) from page 29, especially the maps on page 35, and the [research log](PROGRESS.md).

## Where physics helps

Mean results for 24 coherent probes per map, 20 synthetic environments, six APs and 24 receivers. NMSE is normalized squared complex field error. Lower is better. Loss is buffer overflow as a fraction of offered packets.

| Map | NMSE | Packet loss | Switches per device-step |
|---|---:|---:|---:|
| Nearest probe | 0.928 | 3.74% | 1.29% |
| Data-only sine network | 0.514 | 3.14% | 3.78% |
| Helmholtz PINN | 0.039 | 1.25% | 3.32% |
| Classical plane-wave ridge | 0.032 | 1.11% | 3.25% |
| PINN with 15% wavenumber error | 0.772 | 3.01% | 3.62% |
| True map at reported position | 0 | 0.80% | 3.18% |

The PINN reduced loss against its matched data-only network in 20 of 20 environments. The mean reduction was 1.89 percentage points (paired 95% t interval 1.51–2.27). A plane-wave solver using the same physical assumption performed slightly better on average. This is evidence for wave physics in this controlled model. No neural superiority, switch-budget compliance or real-world performance claim follows.

**The failure case motivated a new test.** A 2D slice through elevated 3D sources violates the 2D equation in general. The PINN's mean NMSE rose to 1.457. An exploratory test on 20 fresh environments used three probe heights. The 3D PINN reduced loss from 2.05% to 1.56% against its matched twin and improved on 19 of 20 seeds. Classical 3D plane waves averaged 1.36%. With 96 central-plane probes, a 2D PINN reached 1.40% but switched more. Extra survey heights improved the complex map without demonstrating lower loss than this dense 2D alternative.

## Implementation

- [Field solver](field.py) fits both quadratures of each AP field. For each sine feature the normalized Helmholtz operator multiplies it by one minus the squared length of its frequency vector. Output weights combine those terms before squaring. Analytic differentiation includes changes in the frequency factor. Unlike the Study 05 output offset, this loss directly penalizes a PDE residual at unlabelled positions.
- [Main protocol](protocol.md) and [replays](experiment.py) use known exterior Hankel sources, independent field labels, paired noise, a shared 0.55 switching cost and a 100 ms decision lag. Map fitting sees only survey coordinates and noisy complex values. The correct wavelength is known except in the wrong-k control. Generated data match the assumed equation in the primary case. This is a favourable inverse problem and sparse samples need not identify a unique field.
- [Volume protocol](volume_protocol.md) and [3D replay](volume.py) use exterior spherical sources. The 3D data-only and PINN models start from the same parameters. The classical solver uses direction vectors on a Fibonacci sphere. All maps are fitted separately per environment. One fit per method per environment leaves sensitivity to initialization open.
- [Results](results) include 520 primary and sensitivity rows plus 100 follow-up rows. Contrast arrays contain lower bound, mean, upper bound in percentage points and count favouring the PINN. Only the original sparse comparison to the sine network is primary. The example checkpoint holds the first map's 2D PINN, observations and AP 1 comparison fields. Runtime excludes fitting and measurement. It covers a controlled host microbenchmark, not a phone.
- [ns-3](ns_check.cc) independently simulates three single-link point-to-point schedules. Packet totals agreed in all three. DISTMOB's mean delay was 4.12–4.99 ms higher because of tick-end completion. This check covers neither wireless propagation nor handovers.

## Reproduce

Use Python 3.12 inside this directory in a full checkout with the earlier studies present. The checked-in ns-3 CSV allows the Python pipeline to run without installing ns-3.

```sh
python -m pip install -r ../iteration03/requirements.txt
export OPENBLAS_NUM_THREADS=1
python experiment.py
python analysis06.py
python volume.py
python volume_summary.py
python benchmark.py
python -m unittest -v
python make_handbook.py
```

On PowerShell set `$env:OPENBLAS_NUM_THREADS = "1"`. Scripts regenerate this study's results. Host timing varies. Recheck narrative values after changes to the protocol. For an independent rerun of the queue check on Linux x86-64 with g++ and Python 3.12, use the packaged C++ headers and libraries directly. The Python cppyy binding is unnecessary.

```sh
python -m pip install --no-deps --target /tmp/distmob-ns ns3==3.44.post0
NS3_ROOT=/tmp/distmob-ns/ns3 bash ns_check.sh
python analysis06.py
```

## What a measured test would require

The [survey adapter](validate_survey.py) accepts a calibrated CSV with header `x_m,y_m,split,re0,im0,re1,im1,re2,im2,re3,im3,re4,im4,re5,im5`. Supply a centered square extending one wavelength either side of zero and spatially held-out locations marked fit or test. Run `python validate_survey.py survey.csv --wavelength-m 0.125` only if that wavelength is correct. It reports per-channel test NMSE. The importer has been tested on generated records. No real trace is bundled.

Each column pair must refer to a fixed source or antenna channel at one frequency. Maintain a common phase reference across positions per channel. Verify timing, frequency drift, orientation, position precision and channel stationarity. RSSI-only observations cannot be used as complex labels. Do not treat antennas in a single array as six independent APs or infer mobility performance from reconstruction alone.

The [University of Stuttgart DICHASUS collection](https://dichasus.inue.uni-stuttgart.de/) is a candidate for measured CSI and position labels. Review its [phase and time offset notes](https://dichasus.inue.uni-stuttgart.de/tutorials/tutorial/rev2-datasets/) before fitting any field. Array coherence does not guarantee phase alignment across a moving survey. For context see [physics-informed wave-field reconstruction](https://arxiv.org/abs/2603.02231) and the [ns-3.44 model library](https://www2.nsnam.org/docs/release/3.44/models/singlehtml/index.html). No result here is drawn from a measured CSI dataset.
