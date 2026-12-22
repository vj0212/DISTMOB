# Study 08 | A strict switching budget

The question is whether the simulation can respect the 2% limit on **every journey** and how much packet loss changes if it does.

- Reserve seeds 1201 through 1220 for this comparison. Use Study 07's clean reported positions, three network initialisations per neural method, one deterministic plane-wave fit and the existing [switch penalties](../iteration07/results/lock.json). No additional fitting of penalties.
- Compare the original penalty controller with a paced controller on identical traffic and channels. Each device's access point change counts once, including the first decision. There are 24 devices and 240 decisions per journey.
- The allowance is floor(0.02 × 5,760) = 115 changes. Charge the first balanced assignment and release the remaining allowance evenly across the remaining 239 steps. Roll unused changes forward. If a proposed assignment exceeds the allowance, keep the previous balanced assignment for that step.
- Report the number of journeys above 115 changes and the mean loss (dropped / offered) for each method. Also report average switching and the maximum count. Equal numbers of starts per seed give each environment equal weight within each method. Starts on the same seed are correlated.
- The limit is cumulative per simulated journey. It does not bound every time window or every user's switching. Rejecting an entire proposal can miss useful partial moves. This is a feasible heuristic with a known horizon, with no claim of optimality.

## Numerical reproducibility

In the initial floating-point run, the same inputs produced 29 PINN penalty violations locally and 28 on a second CPU. The cap held in both runs. The solver has repeated slots with identical capacity, so tiny cost differences can change an assignment and every subsequent switch. To make ties reproducible, this revision rounds both service costs and switching penalties to integer millionths for **both** controllers before solving. The reported comparison uses the rerun. Study 07 retains its original numerical convention.
