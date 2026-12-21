# DISTMOB research record | 21 December 2026

The question evolved from choosing an access point to understanding how physical knowledge changes the packets that arrive.

| Study | Decision and evidence |
|---|---|
| [01](../PROGRESS.md) | Equal airtime exposed weak links that the original allocator could hide. |
| [02](../iteration02/PROGRESS.md) | Separate a switch penalty from a hard quota. |
| [03](../iteration03/PROGRESS.md) | Follow finite queues, packet loss and delay under service interruptions. |
| [04](../iteration04/PROGRESS.md) | Evaluate forecasts through actual assignments. Prediction quality alone can mislead. |
| [05](../iteration05/PROGRESS.md) | Test risk calibration and direct versus residual learning. An output offset gave no clear advantage. |
| [06](../iteration06/PROGRESS.md) | Put the wave equation inside training. Test wavelength mistakes, geometry mismatch, a 3D alternative and classical solvers. |
| [07](README.md) | Retune switch costs, repeat neural fits, perturb position reports and expose the packet replay. Check a compact C++ implementation. |

## Release checks

Started from 1a7dde52508d. Repeated the sweep and confirmation with one OpenBLAS thread. Development, locked costs, confirmation and summary reproduced byte for byte. Verified trial pairing, cost locking, packet conservation, replay events, slot counts and offline controls. The C++ grid comparison passed on x86-64.

## Decision

Keep the PINN as the central controlled experiment. It consistently improves on the matched sine network here. Retain classical plane waves as a serious implementation candidate. The holdout target was missed and no measured validation is claimed. Seeds 1001–1006 and 1101–1120 have now been examined. Reserve new environments for any future hard-budget comparison.
