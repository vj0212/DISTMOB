# A wave map before a handover
## The change in the research question
Imagine a robot crossing a factory floor. A survey recorded the radio channel at a few positions. Between them, waves can reinforce or cancel each other. Two nearby places can therefore have very different connection quality. Can the robot use the survey to choose an access point before it enters a weak spot?
Earlier studies assumed a fresh reading of every candidate connection. Here the controller gets a position and a fitted map instead. The PINN estimates the wave field. The assignment algorithm still decides who connects where. A separate simulator scores the actual service.
## What a probe measures
A monochromatic field has amplitude and phase. We represent one scalar component using a complex number u = a + i b. Received power is proportional to a squared plus b squared. All locations need a stable reference for phase for each channel. A constant rotation of an entire channel preserves power, but arbitrary rotations at individual locations destroy its spatial pattern.
## A local experiment
The square is two wavelengths wide in each direction. Six candidate APs each have five exterior source contributions with random phases. For the primary experiment we generate cylindrical waves with a Hankel function. The fitted models never see source positions, phases or the hidden grid values.
At 2.4 GHz a free-space wavelength is about 12.5 cm. The square would span about 25 cm. This is a local fading experiment for small movements. It cannot establish performance across a campus. Devices are simulated receivers with no physical size.
## What counts as success?
The map should reconstruct unseen complex fields and improve network service. A small differential-equation residual alone proves neither. We score the hidden field, convert estimates to rates, run assignments and replay packets against the actual field.
> This study makes sparse field reconstruction the central prediction problem. Its results cannot be compared directly to losses from the earlier, larger mobility scenarios.

# The equation inside training
## Assumptions first
For a time-harmonic scalar field in a homogeneous, lossless, source-free region, the wave equation reduces to the Helmholtz equation. The sum of spatial second derivatives is the Laplacian. The wavenumber k is 2 pi divided by the wavelength. In our wavelength coordinates k equals 2 pi.
    Laplacian(u) + k^2 u = 0
We enforce it separately on real and imaginary components. It generally does not hold for power, log signal strength, packet loss or an AP identifier. The exterior sources avoid singularities inside the fitted square. Sparse interior samples anchor the field. No measured boundary conditions or unique solution are assumed.
## A differentiable coordinate model
The network receives position x. Each sine unit has a learned frequency vector w and phase b. A learned linear map combines the units into 12 outputs, two components for each AP. Differentiating twice gives a closed form, so the code needs no automatic differentiation library.
    h = sin(2 pi w dot x + b)
    Laplacian(h) = -(2 pi)^2 |w|^2 h
    normalized residual per unit = (1 - |w|^2) h
We combine the residuals through the same output weights before squaring. The optimizer adjusts frequencies, phases and weights, including the derivative of the frequency factor. Tests compare the analytic derivatives with numerical differences.
## Why this qualifies as a PINN
The loss adds mean squared data error at survey points to mean squared normalized equation residual at 128 unlabelled interior points. The matched data-only network sets the residual weight to zero. Both use the same 96 sine units, initialization, measurements and 600 full-batch Adam steps. An intentionally incorrect wavenumber provides a second control.
> The earlier residual network learned an adjustment to a rate estimate. This network directly penalizes violations of a governing differential equation.

# Does the equation change service?
## Paired sparse surveys
For each of 20 independent environments we measured six complex fields at 24 locations. Noise has standard deviation 0.05 per real component. Each map is fitted separately. The unseen evaluation grid has 41 by 41 points. NMSE divides total squared complex error by total true field energy before averaging environments. Lower is better.
@primary
Nearest copies the nearest sample. Sine is the matched data-only model. Plane fits 64 exact plane-wave directions by complex ridge regression. Wrong k raises the assumed wavenumber by 15%. Exact gives the true map at the last reported position, with no advance knowledge of receiver motion.
## How a field becomes packet loss
Full-slot rate is the smaller of 24 and 8 log2(1 + 10 |u|^2) Mbps, with a numerical floor. The factor 10 is a synthetic power scale. Four receivers share each AP. The same optimizer sees each map, the current demand and the same 0.55 switching weight. There is a one-step decision delay, 20 ms interruption, 64-packet queue and 240 decisions per journey.
## What the comparison supports
The PINN lowered packet loss against Sine on all 20 seeds. The mean reduction was 1.89 percentage points (paired 95% interval 1.51 to 2.27). Plane achieved lower average loss than the PINN. The comparison therefore supports incorporating wave physics, without establishing that neural training is the best way to do so.
The switch rates differ under the common cost. Both wave methods exceed the earlier 2% target. The confidence interval uses 20 paired environments, not individual grid positions or packets.

# When the wave model fails
## Change one input at a time
Each row reports mean packet loss. Dense increases survey locations to 64. Noisy multiplies the noise standard deviation by four. Stale adds a further 100 ms of position delay. Elevated replaces cylindrical waves with spherical waves from sources two wavelengths above the survey plane.
@stress
## Why height matters
A field in three dimensions satisfies a three-dimensional equation. At a single height the vertical second derivative is missing from the two-dimensional calculation. Its value need not be small, even if the receiver never leaves the floor.
    u_xx + u_yy + k^2 u = -u_zz
With elevated sources, the mean normalized complex error increased to 1.457 for the two-dimensional PINN. This is worse than always predicting zero field. A field can be wrong in phase yet still give partly useful power estimates. This is why both the complex error and the packet replay matter.
## A second experiment
We retained the original failure and designed an exploratory test using 20 new seeds. All probes share the same reference. A central survey at height zero is supplemented with two layers at plus and minus one quarter wavelength. The receiver still moves on the central plane.
The three-dimensional PINN and its data-only twin use identical observations. A separate two-dimensional PINN receives the same total number of measurements, all on the central plane. A spherical set of plane-wave directions provides a classical comparison. The next page shows whether the additional measurements justify their cost.

# Are extra survey heights worth it?
## A fresh test with spherical sources
We compared 32 or 96 central-plane samples with 96 measurements split evenly across three heights. Every neural model in this follow-up has 192 sine units and 384 interior physics points when constrained. The classical solver fits 192 plane-wave directions on the unit sphere. The same four-slot policy scores every map on the central plane.
@volume
## Two separate questions
Adding the 3D equation reduced loss against the 3D sine model on 19 of 20 seeds. The reduction averaged 0.493 percentage points (exploratory paired 95% interval 0.335 to 0.651). This comparison holds the measurements fixed.
Spending the same 96 probes on one plane produced a worse complex map than the 3D PINN but slightly lower mean packet loss and more switching. The three-height survey did not establish a packet-loss advantage over dense sampling on one plane. The classical 3D solver recorded the lowest average loss. Secondary estimates have no multiple-comparison adjustment.
## Where this leaves the project
A strong research question is which field assumptions justify a particular survey design. Keep the physical equation, neural solver, classical comparator and downstream service test together. Compare measured channels and check performance under similar switching rates before recommending deployment.
The study uses idealized isotropic sources in uniform material. It has no measured walls, dielectric boundaries, polarization, frequency-selective bandwidth, antenna orientation or real positioning errors. A full Maxwell solver is outside this experiment. We did not train one map that transfers to a new room.

# An independent queue check
## What ns-3 can verify here
The separate C++ program sends 2,500 packets in ten seconds on a point-to-point link. Arrivals alternate between two and three packets every 10 ms. Each packet on the wire is 1,500 bytes including a two-byte header. A 63-packet waiting queue and one in transmission match our 64 slots. The link has zero propagation delay.
Counts agreed for every tested link. The last two columns compare mean delay of completed packets, in milliseconds. Rates are in Mbps.
@queue
## Why the delay differs
ns-3 records receipt when transmission finishes. DISTMOB rounds completion to the end of the 10 ms tick. The resulting mean delay was about 4.1 to 5.0 ms higher here. For very short delays this difference matters. The agreement covers those three single-link cases only. It cannot verify Wi-Fi contention, wave propagation, mobility or controller behaviour.
## Runtime and measurement requirements
On this host, the median fitted 2D PINN lookup plus assignment took about 0.125 ms for 24 receivers and six APs over 1,000 timed calls. Offline training, surveying, synchronization and signaling are excluded. This is not a measurement on a mobile device.
A field trial needs positions in metres, wavelength, complex coefficients on the same subcarrier, consistent phase across positions and a stationary environment. The survey adapter expects six calibrated channels and rejects overlap between fitting and evaluation locations. Testing its input format on generated records does not constitute measured-channel validation.
## Reproduction
See iteration06/README.md for scripts, assumptions and data sources. The first study used seeds 801 to 820. The height follow-up used 901 to 920. Keep those seeds out of future untouched tests.
