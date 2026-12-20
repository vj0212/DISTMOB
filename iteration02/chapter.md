# How sticky should a connection be?
## A phone call on a crowded campus
Your phone can stay with a distant access point or move to a better one. Moving too often can interrupt a conversation. Staying too long can leave too little capacity to carry it. This study counts changes of connection. It does not yet simulate how long a call cuts out.
## A switching weight is a preference
A controller scores possible connections. A larger weight makes every change look more expensive. At the old weight of 1.15, moving one device adds 1.4375 to the cost. At 0.10 it adds only 0.125. Neither number is a delay in seconds.
## The decision rule
For each device and candidate AP, let q be that AP's proposed number of devices. Divide the predicted full-slot rate by q. Let s be the smaller of one and that shared rate divided by current demand. A fully served device earns s = 1.
    cost = -s + 0.8 (1 - s) + 0.15 risk + 0.03 mobility
           + 1.25 weight x changed
Here changed is one for a new AP and zero for staying. A device going from half service to full service reduces the first two terms by 0.9. With everything else equal, that gain covers a 0.125 charge but falls short of 1.4375. The actual solver considers all devices together.
## What the solver sees
An assignment matrix has 24 rows for devices and 24 columns for AP slots. Each row and each column must be used once. SciPy's linear assignment solver minimizes the sum of costs for the current decision. It does not solve the whole journey in advance.
> The research question is how much missed demand we can avoid while keeping the number of connection changes within an explicit budget.

# Designing a fair comparison
## Separating the practice journeys from the exam
We reused ten development journeys, seeds 11 to 20. On each, we tried 12 switching weights with four devices per AP. Of the settings with at most 2% mean switching, we chose the one with the lowest mean outage. A tie goes to the smaller weight. The 2% threshold is an experimental choice, not a network standard.
## Three ways to challenge the result
Load-aware fills APs greedily using the current share after a device joins. Hysteresis stays put unless another signal is stronger by more than a margin. We kept the original 1.8 dB margin and selected the closest switching rate from 13 margins on development data. The chosen 9 dB rule provides a roughly comparable rate of changes.
The flexible planner can keep four devices per AP or move one slot between two distinct APs. Six possible donors times five recipients gives 30 alternatives plus the original. Each alternative recomputes rates for everyone. All 31 assignments use the same weight. This tests limited flexibility, not unlimited load balancing.
## A subtle cancellation
When all APs must have four devices, the total AP-only risk penalty is always four times the sum of the six AP risk penalties. It cannot change the winning assignment. A risk estimate shared by every device on an AP matters directly only when counts can vary. Predicted link rates still respond to disturbances.
## Confirmation
The script writes selection.json before evaluating seeds 101 through 130. The seven policies see the same 240 observations and initial connections per journey. A switch is counted even on the first step. Each journey contains 5,760 device decisions. One whole journey is the unit of statistical comparison.
> Results on new synthetic journeys test sensitivity to randomness within this model. They do not establish performance in a different building or on real hardware.

# Reading the trade-off
## Development journeys only
The curve shows the mean of ten journeys for each fixed-quota weight. Moving left means fewer changes. Moving down means fewer device-steps with inadequate capacity. The dashed line is the 2% average switching budget.
@curve
## How the choice was made
At weight 0.05 the mean switch rate was 2.37%, above the budget. At 0.10 it fell to 1.85%, with 10.10% outage. Raising the weight to 0.15 reduced switching to 1.36% but raised outage to 10.55%. The full sweep is in development.csv.
## What a rate means
A 2% switching rate means two changes per hundred device decisions on average. The same device can switch repeatedly. Individual journeys can exceed the budget. Outage here includes any shortfall, even if most requested traffic could still be carried.

# What held up on fresh journeys
## Mean outcomes across 30 paired journeys
@table
P05 is the average across steps of the fifth percentile of available Mbps across devices. Served measures how much requested traffic could be carried. Outage measures how often demand was missed. One severe shortfall can lose more data than several small ones.
## The cost of stability
With the selected weight, outage fell on all 30 journeys relative to the original weight. Switching stayed below 2% on average, although five journeys exceeded it. Removing the switching charge saved a further 0.62 percentage points of outage but pushed switching to 5.69%.
## Why keep four slots per AP?
Offering a single slot transfer raised the fraction of demand served and improved P05 slightly. It also exceeded the switching budget on every journey. Outage favoured each planner on 15 journeys. The paired difference was too uncertain to claim an outage advantage for either.
## Uncertainty in the comparison
For each journey subtract comparator outage from selected outage. Average the 30 differences. A paired 95% interval uses that mean plus or minus the 97.5th percentile of Student's t with 29 degrees of freedom times the sample standard deviation divided by the square root of 30.
@interval
These intervals assume independent journeys and are unadjusted for multiple comparisons. The original weight is the primary comparison. Other contrasts are exploratory.

# How to audit the experiment
## From movement to a six-step prediction
network.py generates 24 walkers on a 120-unit square with six APs. It folds positions at a boundary while keeping the old velocity convention for comparability. A walker can linger near a wall. This is a limitation of the inherited scenario. Demand ranges from 1 to 7 Mbps.
The AP disturbance retains 90% of its previous value, adds Gaussian noise and occasional bursts, and is clipped to +/-15 dB. The observer blends 24% current loss with 76% previous estimate. Variation blends 18% absolute change with 82% previous variation.
    predicted loss = 0.9^6 estimate + 0.08 burst x 0.9^5
    risk = |estimate| + 0.7 variation + 0.12 |burst|
    mobility = (speed / 2.3) x (predicted distance / 120)
The prediction uses today's observations. No policy reads tomorrow's trace. The planner assumes current demand persists. The evaluator uses current signal and equal airtime. Pages 1 to 6 preserve the first study and its historical file paths.
## Reproduce from the iteration02 directory
    python -m unittest -v
    python experiment.py
    python analysis.py
    python book.py
The new engine matched 80 earlier reference values to absolute tolerance 1e-10. Two complete runs reproduced the same four output files byte for byte. The Markdown sources and results generate this PDF. No earlier simulator is imported.
## The next experiment
Introduce a time unit, a queue and a measured or explicitly assumed interruption per change. Track arrivals, deliveries, drops and ending backlog. Test zero interruption first. Keep the current weight as a reference before testing a neural forecast. The present result establishes no advantage for deep learning.
