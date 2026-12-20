# Why a weak connection matters
## DISTMOB  /  Research handbook  /  Iteration 01
Imagine walking through a university building during a video call. The nearest Wi-Fi access point (AP) may be crowded. Another has spare time, but two walls separate you from it. Which connection will keep the call going? How often is it worth switching?
## The first experiment
Put one phone on an otherwise empty AP. Gradually weaken its signal. An empty network gives this phone all the available transmission time. A weak signal still limits how much information it can send in that time.

| Extra loss | Legacy Mbps | Equal airtime Mbps
| --- | --- | --- 
| 0 dB | 24.000 | 24.000
| 20 dB | 24.000 | 1.334
| 40 dB | 24.000 | 0.014

The old calculation gave the phone 24 Mbps throughout. Under the new rule the last connection cannot sustain even a 3 Mbps demand. The test uses a fixed location, seed 11, AP 0, two APs and one phone. Loss is injected directly beyond the usual 15 dB trace limit to test extreme conditions.
## How to read this handbook
Pages 2 and 3 explain the radio model and controller. Pages 4 and 5 interpret a paired experiment and a replay. Page 6 records verification and the next research question. Each chapter describes the model actually used in this iteration.
> A device can have the network to itself and still have a poor connection.

# From signal to available service
## What the simulator knows
A trace is a recorded sequence of simulated events. Users move with small random changes in velocity and reflect at the grid boundaries. Demand varies with time. A disturbance at an AP persists, receives random shocks and sometimes changes abruptly. Reusing the trace gives competing policies the same journey.
## Signal strength and noise
The signal-to-noise ratio (SNR) compares useful signal power with background noise. Decibels express a ratio on a logarithmic scale. A 10 dB loss divides the linear power ratio by ten. The current synthetic model uses grid distance d, AP bias b and disturbance D.
    SNR_dB = 40 - 18 log10(1 + d) (p / 2.35) + b - D
    g = 10^(SNR_dB / 10)       p = 2.35 in the evaluator
The distance offset avoids taking the logarithm of zero. The coefficient and bias are simulation choices. This model has no measured propagation calibration or explicit interference from neighboring transmitters.
## Two ways to share one AP
Legacy uses load-adjusted link scores r and divides the entire AP capacity C in proportion to those scores. For a single positive score above the cutoff, r cancels out. Every occupied AP with enough total score allocates C even when all links are weak.
    Legacy:         T_i = C r_i / sum(r)
    Equal airtime:  R_i = min(C, R_max, B log2(1 + g_i))
                    T_i = R_i / n
Here n is the number of associated devices. C = 24 Mbps is a per-slot ceiling, R_max = 34 Mbps is the radio ceiling and B = 8 is a rate scale. The logarithm is a capacity-inspired approximation. It does not measure Wi-Fi goodput.

# Sharing time and choosing an AP
## A worked example
Two devices share an AP. At 0 dB the linear ratio is 1, so the first device can send 8 log2(2) = 8 Mbps in a full slot. The second has a strong signal and reaches the 24 Mbps ceiling. Each receives half the time.

| Device | Full slot | Half slot | Demand
| --- | --- | --- | --- 
| A | 8 Mbps | 4 Mbps | 4 Mbps
| B | 24 Mbps | 12 Mbps | 13 Mbps

Only B falls short. Total available service is 16 Mbps. Since every full-slot rate is at most C, the sum of n rates divided by n cannot exceed C. Unused time is never reassigned in this model. Devices with low demand may leave capacity unused.
## Who chooses the connection?
RSSI selects the highest signal score. It ignores congestion. Load-aware considers devices in index order and chooses the largest estimated share after adding the arriving device. Order can affect this greedy decision.
Stable-global predicts positions and disturbances six steps ahead. It assigns devices jointly to AP slots using a minimum-cost assignment. With 24 users and six APs, each has four slots. The cost includes shortfall, switching, mobility and risk. Moving can be expensive even when another link looks better.
## Implementation choices
The planner keeps its own path-loss parameter (2.60), signal bias (-1.20 dB), rate scale (7.60) and ceiling (33 Mbps). Both models share the airtime rule. The new path skips the old load penalties because sharing already divides the available time.
> Equal time can yield unequal data rates. The code measures available service separately from how much demand that service satisfies.

# When the ranking changes
## A paired simulation
We ran 10 synthetic journeys (seeds 11 through 20), each with 24 devices, six APs and 240 steps. Each journey ran under three controllers and two service models. Every controller received the same external conditions and initialization seed (20000 plus the journey seed). The 60 runs below form a new experiment separate from the published benchmark.
## Average results across ten journeys

| Model | Controller | Outage | Served | P05 Mbps | Switch
| --- | --- | --- | --- | --- | --- 
| Legacy | RSSI | 56.39% | 74.25% | 2.00 | 17.68%
| Legacy | Load-aware | 32.01% | 90.53% | 3.21 | 22.35%
| Legacy | Stable-global | 18.27% | 94.55% | 2.95 | 0.09%
| Airtime | RSSI | 56.75% | 74.41% | 2.33 | 17.68%
| Airtime | Load-aware | 15.28% | 96.97% | 4.35 | 36.95%
| Airtime | Stable-global | 32.16% | 86.37% | 1.81 | 0.14%

## Reading the measurements
Outage counts device-steps with less available service than demand. A small shortfall counts just as much as a complete loss. Served measures the fraction of requested data accommodated at each step, using sum(min(rate, demand)) / sum(demand).
P05 is the fifth percentile of available rates across devices at a step, averaged over time. Switch counts changes from the previous AP, including the first change from initialization. The CSV also records Jain fairness, (sum T)^2 / (N sum T^2), with a tiny safeguard against division by zero. Equal positive rates give a value near one.
## What the numbers tell us
With equal airtime, Load-aware had lower outage on all ten journeys. It also changed connections much more often. Switching has no simulated interruption here. A real call could suffer during those changes. These averages cannot determine which policy a caller should use.

# Replaying the same decisions
## Separating scoring from behaviour
Changing the model affects both how a controller chooses and how we measure its service. To separate them, save the chosen AP for each device at each step. Then score that exact history under the other service rule without letting the controller respond.

| Controller | Old decisions | Rescored | New decisions
| --- | --- | --- | --- 
| RSSI | 56.39% | 56.75% | 56.75%
| Load-aware | 32.01% | 32.07% | 15.28%
| Stable-global | 18.27% | 36.90% | 32.16%

All cells show outage. The first column of numbers uses legacy scoring. The next two use equal airtime, first with the original choices and then with choices made under the new rule. The CSV stores the alternate score as other_evaluator_outage for both directions.
## What changes for each policy?
RSSI uses the signal alone, so the same devices connect to the same APs. Its replay and fresh results match. This is a useful check on the experiment.
Load-aware gains mainly from different decisions. In the new model it estimates the share after a device joins the AP. The original rule evaluated the existing load. These changes are bundled, so the experiment cannot attribute the gain to either one alone.
Stable-global is particularly sensitive to scoring. Replaying its original choices increases outage by 18.63 percentage points. Choosing again recovers 4.74 points. Fixed quotas, imperfect predictions and switching cost are plausible explanations to test independently.
## Before adding a neural model
Can a simpler change reduce outage while preserving stable connections? Vary just the switching cost on development traces. Reserve separate unseen journeys for confirmation. Compare controllers at similar switching rates and include the low end of throughput.
> A better prediction only helps if it leads to a better connection decision.

# Verification and next steps
## Reproduce from the repository root
Install the packages pinned in requirements.txt in an isolated environment. The experiment and PDF use the existing scientific Python stack. These commands regenerate the CSV and this handbook. The PDF renderer reads the Markdown source, so check the tables against the CSV after each new experiment.
    python -m unittest discover -s tests -p test_airtime.py
    python -m scripts.compare_service
    python -m scripts.build_handbook
## Evidence recorded in iteration 01
Five new tests cover the weak-link example, a hand-calculated shared AP, planner parameters, arriving devices, extreme signals and capacity limits across 13 policy variants. Eight existing test functions passed when invoked directly. A ten-step comparison with the original code matched all recorded metrics for the 11 standard policies on one small trace.
## Source map
distmob/config.py selects legacy by default. Use SimConfig(service_model="equal_airtime") for the experimental rule. In distmob/simulator.py, _airtime_rate computes the share, evaluate_assignments scores chosen APs and choose_assoc implements connection decisions. The planner uses a separate proxy with the same sharing rule.
scripts/compare_service.py writes results/iteration01/comparison.csv. The first run and a second run with replay gave identical results for every original column. Base revision f9fb6eea72d3 identifies the earlier code. See PROGRESS.md for the continuing experiment log.
## Scope and future chapters
This is an abstract simulation. We have yet to model queues, switching delays, interference and real traffic measurements. The existing latency proxy combines demand shortfall and uneven AP loads. It has no time unit.
The communications work comes first. Later chapters will ask whether a trained time-series model improves decisions on unseen journeys compared with simple forecasts. A physical constraint must have a measurable purpose. No neural model has been trained in this iteration.
