# What happens during a handover?
## A video call in a corridor
Imagine a phone changing access points while someone is speaking. During a short silence on the radio, the next pieces of audio keep arriving. There may be room to save them for later. Some might arrive too late to be useful. If the waiting line fills up, new pieces are discarded.
The first two studies compared available service with demand at each decision. This chapter follows individual packets through the waiting line. A temporary shortfall can disappear when the radio catches up. Conversely, a full buffer can discard traffic even if the average connection looks fast.
## The clock
Each of 24 devices moves through 240 decisions. We assign 100 ms to each decision for a 24-second journey. The geometry is still measured in simulation units. These times are assumptions. They do not establish pedestrian speeds or measured equipment performance.
Each decision contains ten ticks of 10 ms. A handover pauses that device at the beginning of a decision. A 20 ms interruption removes the first two ticks, leaving eight for service. Other devices do not inherit the lost airtime. A change from the initial connection also counts.
## A worked example
Take a 3 Mbps link with a 20 ms interruption. At 12,000 bits per packet, 100 ms of uninterrupted service could carry 25 packets. With only 80 ms available, the link can carry 20. If 25 packets are ready at the start, five must wait.
    bits available = 3,000,000 x 0.080 = 240,000
    completed packets = 240,000 / 12,000 = 20
A future burst of spare service can clear the queue. We never save unused radio capacity from an earlier tick for a later one.
> A handover is a pause in service. Whether it actually loses traffic depends on the queue and what happens next.

# Following each packet
## Admissions and departures
Every device has 64 packet slots. At each tick we convert requested Mbps to bits and accumulate the fractional remainder until it forms another whole packet. New packets enter at the back. When space runs out the newest arrivals are dropped. Service starts at the front after admission.
A partly transmitted packet still occupies one slot. Its progress survives a handover. Service is rounded down to whole bits each tick. The queue travels with the device. We assume no retransmissions, expiry, extra signalling traffic or packet reordering.
    accepted = min(arrivals, 64 - occupied slots)
    progress = min(queued bits, prior progress + service bits)
    completed, remainder = divmod(progress, 12000)
## Where did every packet go?
For each device, arrivals must equal deliveries plus drops plus the packets still queued at the end. The simulator checks this identity on every replay. The experiment ends without draining the queues. Pending packets do not count as losses.
## What timing measures
Packet delay runs from admission at tick start to completion at tick end. The fastest possible recorded delay is 10 ms. Jitter here is the mean absolute change in delay between successive completed packets from the same device. Packets from different devices never form a pair.
We report the mean of each journey's 95th percentile delay. Dropped and still-waiting packets have no observed completion time. This can make a congested link look faster than its users experience. Always read delay beside loss and ending backlog.
## Additional warning signs
An immediate return is an A to B to A sequence across successive decisions. A severe shortfall means the service budget after interruption falls below half of that decision's demand. These count connection behaviour and available capacity separately from packet loss.

# Walls and competing transmitters
## Correcting the motion
Previously, a walker reaching the wall could turn back for one step and still point into the wall on the next. The new rule mirrors both the position and the perpendicular velocity. Starting at 119 and moving by +2 on a 120-unit axis now leads to 119, then 117. The forecast also reflects at walls.
On the same 20 seeds the fixed 0.10 planner's service shortfall frequency fell from 9.50% to 7.27% before pauses. Switching rose from 1.60% to 2.56%. This comparison changes the true motion and the forecast together. It does not isolate their individual contributions.
## Sharing a channel
Think of two conversations in the same room. The other voice can make it harder to hear even if the speaker has not moved. The stress case pairs access points 0 and 3, 1 and 4, and 2 and 5. The partner continuously transmits even if it has no associated devices.
The synthetic signal values are ratios to the same noise power. We first convert the partner's dB value into linear power relative to that noise, then add the noise itself. The resulting signal-to-interference-plus-noise ratio feeds the same equal-airtime service formula.
    I / N = 10^(partner SNR_dB / 10)
    SINR_dB = serving SNR_dB - 10 log10(1 + I / N)
## What the stress case tells us
The controller sees its original observations. We replay exactly the same assignments under degraded service. This measures vulnerability to an unobserved competing signal. Actual radios may coordinate, back off or use other channels. No measured interference trace or Wi-Fi protocol is reproduced.
> With corrected motion, the earlier 2% switching budget is missed even before adding packet interruptions.

# Packet outcomes on fresh journeys
## Twenty journeys and a 20 ms pause
Each row summarizes the same 20 journeys on separate channels. Loss is the percentage of offered packets discarded at admission. Mean, P95 and jitter are in milliseconds. Switch is the fraction of device decisions changing AP.
@outcomes
## Primary comparison
@paired
The interval uses one difference per journey and 19 degrees of freedom. It describes variation across independent synthetic journeys under the chosen assumptions. Every other comparison in this chapter is exploratory.
## Which controller would we keep?
The flexible planner recorded the lowest average packet loss and mean delay on separate channels. Allowing one slot transfer also pushed switching to 3.43%. With no switching charge, the fixed planner reached 6.76% switching. The original 1.15 weight stayed below budget but lost considerably more packets.
The fixed 0.10 planner averaged 30.25 unfinished packets across all devices at the end of a journey. Its 0.68% loss and 7.27% pre-pause service shortfall frequency answer different questions. A buffer can absorb a temporary lack of capacity.
> Keep 0.10 as a comparison point. It can no longer be described as meeting the 2% target in this setting.

# Which assumption matters most?
## Frozen decisions under four conditions
The first three columns of results show loss on independent channels. The last column adds one continuously transmitting partner at 20 ms. Each value is the mean packet drop percentage across journeys.
@sensitivity
## A reason to measure the radio first
For fixed 0.10, extending the pause from zero to 50 ms added about 0.13 percentage points of loss. At 20 ms, adding the competing signal raised loss by about 14.83 points. The average P95 delay rose from 102.5 to 431.5 ms. In this particular stress case, ignoring interference costs far more than extending a pause.
The greedy Load-aware controller changed AP on 37.50% of decisions. Extending the pause from zero to 50 ms raised its loss from 1.04% to 6.56%. Interruptions matter most when a policy frequently changes connections.
## Verification and the next study
The six controllers ran on seeds 201 through 220. Four conditions produced 480 replays. We checked each queue, compared a small random experiment with an independent packet-by-packet implementation and reproduced all outputs in a second run. See protocol.md, study.py, packets.py and results in iteration03.
Before training a neural predictor, give a simple controller access to causal interference measurements. Test it at comparable switching rates on fresh journeys. Then ask whether forecasting improves decisions beyond that simpler change. Split by journey before constructing training windows.
