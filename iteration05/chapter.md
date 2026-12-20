# When half the calls fall short
## Averages can hide a service failure
Suppose your call needs 3 Mbps. Four phones share an access point equally. The radio can carry 24 Mbps in a quiet moment and almost nothing when a nearby transmitter is active. Imagine the two states are equally likely.
A forecast of average capacity gives 12 Mbps. Dividing by four gives exactly 3 Mbps. On this calculation there is no shortfall. But the actual phone gets 6 Mbps half the time and zero the other half. Extra capacity when the link is good cannot undo a deadline missed during a bad interval.
## Three quantities, three questions
The next full-slot rate R is the speed this link could provide with all the airtime. Demand D is the latest observed request in Mbps. With four devices per access point, the missing fraction g measures how much of this request would go unmet at the next step.
    g(R,D) = max(0, 1 - R / (4 D))
    failure = 1 if R < 4 D, otherwise 0
In the example the failure probability and expected missing fraction both equal 50%. They can differ. A device receiving 2.7 Mbps every time would always fall short but miss only 10% of its 3 Mbps request.
## From a prediction to a decision
We score a candidate by 1.8 times predicted missing fraction plus 1.25 times the switching weight if the device changes AP. This is the cost from Study 02 with the same constant removed from each candidate. The optimizer assigns all 24 devices to slots at once.
The optimizer uses severity, either estimated directly or derived from a rate. We separately check the predicted probability. Next-step demand and queue state never enter the forecast. The packet simulation still uses actual future demand, pauses and finite buffers.
> Predicting a service shortage is closer to the decision than predicting speed. It is still a proxy for packets discarded by a full queue.

# What the radio equations contribute
## Two possible conditions
The channel calculation on page 14 supplies quiet and busy full-slot rates Q and B from measured signal powers. Study 05 estimates how often a competing transmitter will be active next. It counts transitions on training journeys only, once per AP per step. This removes the need for a scenario label at decision time.
After an idle observation the fitted probability of activity is about 6.18%. After a busy observation it is 93.99%. Pooling across light and heavy journeys creates a single approximation. It can be inaccurate on faster transmitters or when the long-run activity changes.
    p = fitted probability of activity next
    expected rate = (1-p) Q + p B
    expected gap = (1-p) g(Q,D) + p g(B,D)
    failure probability = (1-p) I[Q < 4D] + p I[B < 4D]
I is one when its condition is true and zero otherwise. Two-rate uses the gap at the expected rate. Two-gap uses the expected gap itself. Reactive simply repeats the most recent measured rate.
## A controlled neural comparison
Every neural model sees the same 28 inputs. These are eight observations each of two signal levels and activity, the current request, and all three radio estimates above. All models can learn from the equations. The only change within a direct and residual pair is whether we add the radio estimate back to the network output.
    direct prediction   = network output
    residual prediction = radio estimate + network output
A zero residual recovers the radio rule exactly. A learned correction may compensate for movement and uncertain signals, but a bad starting estimate can also hurt. This is physics-informed residual learning. The experiment imposes no differential-equation loss and makes no classical PINN claim.

# Training and checking probabilities
## Four designs with three starts each
We cross rate versus gap prediction with direct versus residual training. Each model has 28 inputs, hidden layers of 32 and 16 tanh units and two linear outputs. One predicts a rate divided by 24 or a fractional gap. The other predicts the chance of falling short. All 1,490 parameters are trainable.
Training minimizes the sum of the two mean squared errors. Residual models subtract the physical estimates from both labels before training. At inference we add them back and clip each prediction to the unit interval. The optimizer, batch size and 30-epoch schedule follow page 19.
The same three starts (7, 42 and 91) pair initialization and minibatch order across designs. Each start retains the lowest combined validation error. We average outcomes across these separate policies. We never select a lucky start or average the model outputs before deciding.
## Did the predicted probabilities mean anything?
Brier score averages the squared distance between a predicted probability and the observed zero or one outcome. Lower is better. A 70% prediction scores 0.09 on failure and 0.49 on success. The forecast target here is missing current demand at the next link rate, before interruption.
For calibration, group predictions into ten probability bands. Compare the average prediction with the fraction of actual failures in each band. The weighted average absolute gap is called expected calibration error (ECE). The reliability chart pools predictions within each activity condition.
## Why calibration cannot settle this question
All candidate links count toward these scores. Only chosen links carry the simulated packets. The model can predict a potential shortfall accurately and still select assignments that leave too little service for the devices with growing queues.
> The probability output is a diagnostic. Its effect on training is shared across designs. It never directly triggers a handover.

# How switching changed the answer
## Original confirmation experiment
Training, validation, controller development and confirmation use separate journeys. On development data each method selects a weight from 0 to 1.60 in steps of 0.05. We choose the mean switch rate closest to 2% from below. We also test the same weight of 0.60 across all methods.
The first loss column uses the selected weight. The last column reports loss at the common weight. Results average light and heavy activity and 20 fresh journey seeds. Brier score compares probabilities on every candidate link.
@main
## The comparison we specified in advance
@delta
Average both activity conditions and the three starts within each journey before computing uncertainty. The interval uses a paired t calculation with 19 degrees of freedom. The different switch rates matter. Direct gap exceeded the target while residual gap stayed below it.
## A common cost is a different question
At weight 0.60, residual gap minus direct gap was only +0.058 percentage points (95% interval -0.087 to +0.204). Reactive had the lowest mean loss. Identical costs do not yield identical behaviour because the estimated severity changes the incentive to move.
In the fast activity shift every selected controller exceeded 2% switching. The residual gap model's calibration error increased from about 1.6% to 11.1%. This is a reason to monitor reliability under changing radio conditions.

# A closer comparison on new journeys
## Why run another test?
A phone that changes AP more often has more opportunities to escape a weak connection. The original grid left a gap between 2.05% and 1.80% switching for the two neural shortfall methods. We retained the original result and designed an exploratory follow-up.
We chose four methods and a 1.90% target. Using only the original development journeys, we interpolated between adjacent costs and tried nine nearby weights per method. We then froze those choices and tested seeds 701 to 720 under light and heavy activity. All models used the earlier checkpoints.
@fresh
## What survived the closer match?
@finding
The physical correction did not show a clear advantage over the direct network. Both use the same physical features. This comparison tests adding a fixed offset to the output. It cannot tell us whether removing the radio features would help or hurt.
## Decision
Keep the direct gap network as a candidate and the two-state gap rule as the low-complexity reference. No method demonstrated the switching budget under every condition. The observed gain is small enough that sensor quality and runtime on the intended device could matter more.
## Audit trail
Study 05 uses learning.py for training, replay.py for decision experiments, audit.py for paired estimates and followup.py for the new journeys. The original and follow-up protocols are separate. The project still needs independent measurements or a separate simulator for external validation.
