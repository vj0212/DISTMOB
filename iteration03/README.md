# DISTMOB · Study 03

**How many packets get through when a phone changes access points?** A short pause may leave traffic waiting. Only a full queue discards incoming packets in this simulation. A demand shortfall in Study 02 therefore has a different meaning from packet loss here.

Read the [16-page handbook](DISTMOB-Handbook.pdf) from page 12, the [protocol](protocol.md) and the [research log](PROGRESS.md).

## Main result

With a 20 ms pause on separate channels, fixed 0.10 lost fewer packets than fixed 1.15 on all 20 fresh synthetic journeys. Mean reduction was 8.06 percentage points (paired 95% t interval 7.02 to 9.10). We kept the earlier weights unchanged. The experimental 2% switching budget is no longer met by fixed 0.10. Keep it as a reference.

| Controller | Overflow loss | Switch | Mean delay | Mean journey P95 | Jitter |
|---|---:|---:|---:|---:|---:|
| Fixed 0.10 | 0.68% | 2.56% | 21.3 ms | 102.5 ms | 0.67 ms |
| Fixed 1.15 | 8.73% | 0.13% | 67.1 ms | 283.5 ms | 1.80 ms |
| Fixed 0 | 0.62% | 6.76% | 21.5 ms | 102.5 ms | 0.77 ms |
| Load-aware | 2.32% | 37.50% | 41.1 ms | 161.5 ms | 1.95 ms |
| Hysteresis 9 dB | 13.78% | 2.85% | 98.0 ms | 354.0 ms | 2.27 ms |
| Flexible 0.10 | 0.40% | 3.43% | 19.2 ms | 84.0 ms | 0.68 ms |

The flexible planner permits a single slot transfer. It had the lowest mean loss here. Fixed 1.15 was the only tested policy within the switching budget on average. Only the comparison between the two preselected nonzero fixed weights was primary.

## What changed

- [network.py](network.py) mirrors velocity and position at walls. For the fixed 0.10 controller, switching rose from 1.60% to 2.56% on matched seeds. The trajectory and forecast both changed.
- [control.py](control.py) keeps the previous rules. [study.py](study.py) generates each connection history once and replays it with three interruption lengths and one channel reuse stress case. Reuse raises fixed 0.10 loss from 0.68% to 15.51% at 20 ms. The controller cannot observe that extra interference.
- [packets.py](packets.py) counts FIFO admissions, partial service, completions, drops and final backlog. Delay covers admission to completion in 10 ms steps. Jitter measures the absolute delay change between consecutive deliveries per device. Dropped and pending packets have no completion delay.
- [report.py](report.py) checks the paired grid and packet counts. [handbook.py](handbook.py) renders the earlier chapters using the read-only Study 02 renderer and adds [chapter.md](chapter.md). Numeric tables are generated from results. Check narrative figures when rerunning a changed design.

## Reproduction

From this directory in the full repository, using Python 3.12, run

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python study.py
python report.py
python handbook.py
```

The scripts overwrite only the local study outputs. The reference test and PDF build need the sibling iteration02 directory. NumPy powers the simulation, SciPy provides assignment and interval calculations, and Matplotlib renders the book. No new dependencies.

## Evidence and boundaries

[Replays](results/replays.csv) contain 480 rows, one per seed, controller and condition. [Device detail](results/devices.csv) contains 2,880 rows for the primary 20 ms condition. [Wall comparison](results/boundaries.csv) measures pre-pause service shortfalls and switches. [Summary](results/summary.json) uses policy/pause_ms/reuse keys. Loss, severe and switch are fractions. Returns count immediate A-B-A transitions. Severe counts capacity below half demand. The summary reports the signed primary contrast in percentage points.

These are simulated access-link results. Packets are fixed size, arrivals are batched, buffers follow devices, the clock is assumed and physical speeds are uncalibrated. Queue service uses equal airtime with no retries or protocol signalling. The interference case assumes a continuously active partner including idle APs. It is a sensitivity test. Neither end-to-end latency nor real Wi-Fi loss was measured.
