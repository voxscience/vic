# 0110: C1 fit priors are physical ranges, and the C1 simulations draw their truths from exactly those priors

Date: 2026-12-24 (UTC 23:38). Status: PROPOSED.

## Problem
C1 (decision 0103, fresh draw seed 20290101) fails on b coverage: 49 of 59 converged fits cover the true b, against an acceptance
band of 52-60. Convergence is 59/60.

The simulations drew truths from b U(0, 0.9), log10 rho U(-0.7, 0.7), Rp/R* U(0.02, 0.12), u from N(0.36/0.30, 0.05) and no
jitter. The fit used b U(0, 1+Rp/R*), log10 rho U(-3, 3), Rp/R* U(0, 0.5), u N(table, 0.1) and log jitter U(-15, -2).
Simulation-based calibration (Talts et al. 2018) guarantees coverage only when truths come from the prior the fit uses. Here
the b-density degeneracy lets the fit's wide density prior pull high-b truths to low b (prior volume; Gilbert, Petigura &
Entrican 2022). The failure is in how the test was set up, but it also shows that the production prior (densities from 0.001
to 1000 g/cm3, Rp/R* up to 0.5, jitter up to 0.14 in relative flux) is wider than anything physical.

## Rule
1. physfit.fit(prior="0110") uses these priors:
   | Parameter | Prior | Source |
   |---|---|---|
   | Rp/R* | U(0.01, 0.3) | deeper dips are treated as binaries by the vetting |
   | b | U(0, 1 + Rp/R*) | grazing allowed, as before |
   | log10 rho* | U(-2, 2) g/cm3 | subgiants about 0.05; late M dwarfs up to about 75 (TRAPPIST-1, Agol et al. 2021) |
   | jitter | ln(j/sigma) U(-5, 0) | up to the white-noise level |
   | limb darkening | Gaussian(table value, 0.1) in u1, u2 | unchanged |
2. tools/c1_sbc.py with C1_PRIOR=0110 draws every truth from exactly these priors: geometry, limb darkening (restricted to
   physical q1, q2) and jitter. P and SNR are drawn as before; they are not fitted as free with wide priors.
3. The fit for sheets (tools/c1_fit.py) uses prior 0110 once this decision is adopted.
4. Not chosen: a catalogue stellar-density prior. It would tighten b, but it would make the transit-versus-catalogue density
   check circular. That check is vetting evidence (review.py density ratio; EXOFASTv2 and juliet allow such priors for
   characterisation, not for vetting).

## Pass marks (fixed now, before any simulation of the fresh draw)
Fresh draw: 60 simulations, C1_SEED_BASE = 20300101, C1_CONV=v4 (0103 convergence rule unchanged), C1_PRIOR=0110.
1. Coverage on converged fits: Rp/R* 68%, b 95% and density-ratio 95% each inside the 99% binomial acceptance band for the
   number of converged fits.
2. Convergence: at least 54 of 60 fits converge.
3. Every non-converged fit is labelled so wherever a fit is shown.
Smoke runs use seed base 1, never the fresh draw.
Tool hashes (sha256, first 16) at commit c7bac8a: physfit.py 96e8aeaf340484ae, c1_sbc.py 48afaa9fd10cf9f6.
Run: simulations 0-29 here (~/m3/run_c1v5.sh), 30-59 on the second machine; both check these hashes.
Smoke (seed base 1, simulation 0): converged; Rp/R* and b truths inside their intervals.
