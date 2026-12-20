# Research log · 20 December 2026

The goal is to connect communication networks and neural learning through reproducible mobility decisions. Explain each addition in plain language and keep failed hypotheses visible.

## Completed

1. [Equal airtime](../PROGRESS.md) corrected service allocation on weak links.
2. [Stability](../iteration02/PROGRESS.md) isolated switching cost and fixed quotas.
3. [Packet service](../iteration03/PROGRESS.md) added delays, queues and interference. Under corrected motion, the earlier weight missed its switching budget.
4. **Causal forecasting** started from main 11db347bf4b0. Five methods now use the same one-step delay, equal quotas, queue and optimizer. Trained a 1,345-parameter neural network directly in NumPy. No dependency added. Retained epoch 20. Controller development selected 0.60. The primary comparison showed no clear neural advantage on familiar interference. Keep reactive as a practical reference and retain Markov as an analytical comparator. See [evidence](README.md) and [handbook](DISTMOB-Handbook.pdf).

Nine tests passed. A strict test caught floating-point overshoot at the analytical rate ceiling. Explicit clipping changed two low-weight development loss rows but left the selection and confirmation packet metrics unchanged. Two complete executions of the corrected code reproduced the model, learning curve, settings, CSVs and numerical summary byte for byte. Runtime measurements vary.

## Next experiment

Study 05 should test a specific failure mechanism. A mean-rate forecast may conceal the probability that a shared link misses demand. First compare demand-shortfall estimates with point estimates using common measured inputs. Include a simple two-state expected-shortfall controller. Test a channel-based residual or constraint only against a matched unconstrained model with identical features, training budgets and multiple initializations. Separate prediction quality from optimizer changes. Report results at comparable switching rates and reserve new confirmation journeys. Seeds 301–316, 321–324, 331–336 and 401–420 have already been used.

Keep real-trace calibration and independent simulator validation open. No classical PINN or field measurements have been implemented.
