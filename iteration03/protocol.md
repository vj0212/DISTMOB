# Study 03 • Frozen protocol

Use synthetic seeds 201–220, 24 devices and 240 decisions at 100 ms. Hold all six Study 02 rules fixed. Use reflected motion for the main test. A separate paired sensitivity check changes the wall convention for the trajectory and forecast together.

Primary comparison: paired difference in dropped fraction for fixed 0.10 minus fixed 1.15 at 20 ms, independent channels. Report a two-sided 95% t interval across journeys. Describe other outcomes as exploratory. No tuning. Compare 0, 20 and 50 ms on the same decisions. Also test 20 ms with a continuously active co-channel partner per AP. No feedback from queues or interference into choices.

Packets are 12,000 bits, with 64 slots per device including partial service. Admit at each 10 ms tick start, drop overflow, deliver at tick end. Retain partial progress. Measure only completed packet delays. Check offered = delivered + dropped + pending per device. No end drain. Count immediate A-B-A returns and decisions with capacity below half demand.
