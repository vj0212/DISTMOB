# Can a forecast improve a handover?
## The caller's question
Imagine a phone deciding whether to move to a different access point. By the time the decision takes effect, a nearby transmitter may have started talking. Should the phone trust its last measurement, estimate what will happen next, or learn a pattern from recent observations?
The previous stress test assumed a competing transmitter was always active. Here an external interferer can turn on and off. Its received power follows the paired AP's path. Activity is independent of our controller. This makes it possible to compare decisions on the same radio history.
## What each controller knows
Every 100 ms the simulator surveys 24 devices and six candidate APs. We assume it knows each candidate signal, its partner's potential signal even when idle, and the current activity flag. Such complete observations could be expensive or unavailable in a real network.
At time t the optimizer uses current demand and a predicted full-slot rate for t + 1. A connection change costs 20 ms of service in that next step. The queue then sees actual traffic and actual channel conditions. Forecasts never see those future values.
## A common test
All methods wait for eight observations, then make 232 decisions per journey with the same initial assignments and empty queues. Each AP has four slots. The solver divides a candidate's predicted full rate by four and scores unmet demand and switching cost as in Study 02. We remove the old six-step proxy and its extra penalties for every method.
## Read the results in context
The decision delay, signal observations, activity and cost changed from Study 03. Compare methods within this study. Comparing its absolute losses with those on page 15 would mix several changes.
> The forecast answers how much data a link might carry. The optimizer decides who gets that link. We test both steps separately.

# Five competing predictions
## Four rules that need no training
Blind assumes no competing transmitter. Stale uses the effective rate from the observation before the latest one. Reactive repeats the latest effective rate. If the radio changes slowly, this last rule can be difficult to beat.
Markov uses the current transmitter state and the known transition law. Let p be the long-run fraction of active time, r the memory coefficient and a the current activity (zero or one). Q and B are the quiet and busy full-slot rates calculated from today's signals.
    probability of activity next = r a + (1 - r) p
    forecast = (1 - probability) Q + probability B
This rule has privileged knowledge of the scenario parameters. It assumes signal levels stay fixed for one step. Movement and disturbances can still change them.
## A numerical example
In light traffic p = 0.20 and r = 0.80. After an active observation the next active probability is 0.84. If the quiet rate is 20 Mbps and the busy rate is 5 Mbps, the predicted full-slot rate is 7.4 Mbps. Four users sharing that AP would each be assigned an estimated 1.85 Mbps for a link with these conditions.
## A small neural sequence model
The fifth method takes eight readings of three variables per candidate link. These 24 ordered values enter two hidden layers of 32 and 16 units and a single linear output. The same 1,345 trainable weights and biases serve all 144 links. It is a feed-forward network over a fixed history, with no recurrent state.
    h1 = tanh(x W1 + b1)     h2 = tanh(h1 W2 + b2)
    z = h2 W3 + b3           rate = clip(12 (z + 1), 0, 24)
Signals are centered at 8 dB and divided by 10. Flags map to -1 or +1. Training targets use rate / 12 - 1. Clipping at inference respects the simulator's radio ceiling. This alone does not make the network a PINN.

# How the network learned
## Keep complete journeys apart
Split before building windows. Training uses seeds 301 to 316. Validation uses 321 to 324. Both alternate light and heavy activity. Randomly sample 4,096 candidate links and times per journey without replacement. The 65,536 training examples share history within journeys, so they do not represent independent experiments.
## Learning from the error
For a batch of 512, minimize mean squared error in scaled output. The gradient at the prediction is twice the prediction error divided by the batch size. Propagate it backward through each weight matrix. Multiply by 1 - h squared at each tanh layer. This reduces the influence of saturated hidden units.
    output gradient = 2 (prediction - target) / batch size
    weight gradient = previous activations transposed x gradient
Adam tracks a moving average of the gradient and its square, corrects the initial bias and divides the update by a scale based on the square root of the second moment. We used learning rate 0.002, decay factors 0.9 and 0.999, and epsilon 1e-8. NumPy implements the forward pass and these derivatives directly.
## Picking a checkpoint
We trained for 30 passes through the data with initialization and shuffle seed 42. Epoch 20 gave the smallest validation root mean squared error, 3.851 Mbps before clipping. We saved its weights. Finite differences checked a high-gradient entry in each of the six weight and bias arrays.
## A separate decision experiment
Controller development uses seeds 331 to 336 under both activity levels. Of seven switching weights we choose the lowest average loss subject to every method averaging at most 2% switches. The common weight is 0.60. This budget is a design choice, not a guarantee on future journeys.

# When lower error costs more packets
## New journeys in familiar conditions
Light and heavy activity have long-run fractions of 20% and 80%, each with memory 0.80. Each of 20 held-out seeds (401 to 420) runs both conditions. Results use the common switching cost. RMSE and MAE are full-slot errors in Mbps. Delay is the mean for completed packets in ms.
@familiar
## Primary result
@primary
For each seed we average the neural minus Markov loss differences over the two conditions. The paired interval uses 20 seed differences with 19 degrees of freedom. The two runs from a single seed share motion and random draws.
## Why the rankings can differ
All links count equally in prediction error. Only selected links carry packets. A small rate error near a demand threshold can alter a decision, while a larger error on an unused link may never matter. This is one plausible explanation. We did not isolate the cause experimentally.
## An important control
The secondary comparison chose each method's closest development switch rate to 2% from below. Only Blind changed weight, to 0.45. Actual switching rates remain different. In a separate development check, a single-slot transfer reduced neural loss from 11.83% to 8.86% but pushed switches just above budget at 2.04%. That alternative was not selected using the confirmation results.

# A faster-changing channel
## A pattern absent from training
The activity fraction is 50% with memory 0.15. The transmitter's latest state now offers less information about the next step. Both parameters change, so this experiment cannot isolate the effect of memory alone.
@fast
## Different answers to different objectives
Reactive recorded the lowest average loss but slightly exceeded the 2% switching target. Stale had the lowest loss among methods below the target here. Neural lost fewer packets than Markov on every fast journey, while also changing connections more often. These are exploratory observations from a single synthetic shift.
## How expensive was a decision?
@timing
## Where to go next
Keep the reactive method as a reference. Test whether the controller benefits from estimating the probability of failing to meet demand, especially for links near a decision boundary. Compare at similar switch rates. For a physics-informed experiment, give a matched network the same observed inputs and test whether a channel-based residual improves outcomes.
The simulator still has no field measurements. Do not use these seeds for another untouched test. The trained weights, learning curve, controller selection and per-journey outcomes are in iteration04/results.
