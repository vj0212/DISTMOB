# DISTMOB | Where does the signal fade?

A robot is sending data as it moves. Two radio waves cancel each other, the connection slows down and packets start waiting. Should the robot change access points? A switch interrupts service for 20 milliseconds. Staying too long could fill the queue.

**Can 24 radio measurements help make that decision?** This simulation uses a physics-informed neural network (PINN) to reconstruct the signal between survey points. The test of the map is what happens to the packets.

[Open the offline lab file](DISTMOB.html) · [Read the four-page brief](iteration07/DISTMOB-Brief.pdf) · [Explore the 39-page handbook](iteration07/DISTMOB-Handbook.pdf) · [Reproduce the results](iteration07/README.md)

![One simulated transmitter. Dark areas indicate weak service. The PINN recovers more of the reference pattern from the same white survey points.](iteration07/field-comparison.png)

## Try it in one minute

1. Open [DISTMOB.html](DISTMOB.html) on GitHub, choose **Download raw file** and open the saved file in a recent browser. Everything runs offline. No installation, account, GPU or radio equipment is needed.
2. Keep **Receiver 01** and **Helmholtz PINN**. Click **Next loss**. At 3.1 seconds packets have nowhere to wait. Drag the timeline back to see when capacity first fell below demand.
3. Choose **Data-only network**. This replays the same route and traffic under different decisions. Watch the access point, queue and lost packets. **Next switch** finds a handover. Rotate the map or choose **Top view** to follow the route.
4. Try **Map error** to compare the selected map with the simulator's hidden answer. **Training spread** shows how much three neural fits disagree. Scroll to the evidence table to compare this journey with all test environments.

The surface height represents capacity over a two-dimensional patch. The replay shows one precomputed, synthetic journey. The study below averages separate environments.

## What changed when we added physics?

Each network fits the same noisy measurements of signal amplitude and phase. The PINN also checks whether its predictions obey the Helmholtz wave equation between measurements. A classical solver builds the map by adding plane waves. Both exploit the same wavelength information. A reference has the exact field at the reported position, and still has to cope with movement.

| Map used by controller | Packets lost | Decisions that switched AP | Mean delivery delay |
|---|---:|---:|---:|
| Data-only sine network | 3.505% | 1.982% | 44.0 ms |
| Helmholtz PINN | 2.067% | 2.093% | 36.5 ms |
| Classical plane waves | 1.918% | 2.068% | 36.2 ms |
| Reference field | 1.597% | 2.156% | 34.1 ms |

**About 14 fewer packets lost per 1,000 offered.** After separate switch-cost tuning, the PINN improved on its data-only twin in 20 of 20 held-out simulations. The mean reduction was 1.438 percentage points (paired 95% interval 1.167–1.710). At a shared cost the PINN also reduced loss and switched less often.

**Two caveats matter.** The PINN exceeded the 2% switching target on new environments. Plane waves had slightly lower mean loss, with an interval for the difference that includes zero. Physics helped here. The experiment leaves open whether a neural model is worth deploying over the classical solver. All results use simulated fields and traffic. A real building could violate the equation used here.

## Can we enforce the switching limit on every journey?

[Study 08](iteration08/README.md) compares the same controller with and without a hard switching budget on 20 fresh simulated environments. The PINN controller averaged just under 2% switching, yet it broke the limit on 29 of 60 replays. A rule that saves unused switches for later kept all 60 within budget.

| PINN controller | Replays above the limit | Mean packet loss |
| --- | ---: | ---: |
| Switching penalty | 29 / 60 | 2.144% |
| Penalty plus a hard limit | 0 / 60 | 2.394% |

The cost of enforcing the limit was about **2.5 extra packets lost per 1,000**. Each environment has three paired neural initialisations. The offline lab above shows Study 07. [Read the new protocol](iteration08/protocol.md) · [Inspect the replays](iteration08/journeys.csv)

## For a technical review

- **Communications** — complex fields, interference, shared airtime, handovers, finite queues and delay. Follow a packet in [Study 03](iteration03/README.md) and inspect the [independent queue checks](iteration06/README.md).
- **Neural networks** — coordinate inputs, sine features, exact spatial derivatives, optimization, matched controls and sensitivity to initialization. See [Study 06](iteration06/README.md) for the wrong-wavelength and elevated-source failures, including the separate 3D experiment. The main PINN is a compact single-hidden-layer model.
- **Experiment design** — [frozen protocol](iteration07/protocol.md), [raw confirmation rows](iteration07/results/confirmation.csv), [summary](iteration07/results/summary.json) and [C++ inference](iteration07/edge/radio.hpp). Read [Study 07](iteration07/README.md) for the switches, uncertainty and runtime boundaries.

[Study 08](iteration08/README.md) · [Studies 01 through 07](iteration07/PROGRESS.md) · [Original simulator and setup guide](https://github.com/vj0212/DISTMOB/blob/1a7dde52508d7815e437cd1a16d4ad3440553144/README.md)
