# 0079: the physical transit fit (C1) is calibrated by simulation before its numbers are used

Date: 2026-12-23 (UTC). Status: pass marks fixed before any simulation was run.

## Why

Trust test C1 asks for a limb-darkened transit fit with impact parameter, grazing test and stellar density with uncertainties.
Single synthetic cases showed a bias in 10-minute bins that vanished at native 2-minute cadence; the 7 real fits are mostly not
converged by emcee's documented rule (50 autocorrelation times and a < 1% change), and 5 of 6 give densities below the catalogue.
Whether the reported intervals mean what they say can only be shown on many simulations with known truth (Cook, Gelman & Rubin 2006;
Talts et al. 2018).

## Method

tools/c1_sbc.py: 60 simulations (seeds 20270101 + i), truths rp/rs U(0.02, 0.12), b U(0, 0.9), density log-uniform 0.2-5 g/cm3,
P U(2, 10) d, total transit SNR U(15, 60), limb darkening near the prior; one sector at 2-minute cadence, white noise; production fit
settings (exp_min 2, max_steps 40000, seed 1). Limits: white noise only (red noise and detrending are tested by C3 and the injection runs).

## Pass marks

Coverage within the central 99% binomial acceptance range for n fitted simulations: rp/rs 68% interval (nominal 68%), b 95% interval
(95%), density-ratio 95% interval (95%). Also reported: share converged by the emcee rule. If coverage fails, the fit's numbers are
not shown as measurements on sheets until fixed.
