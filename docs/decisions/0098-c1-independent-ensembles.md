# 0098: C1 convergence by independent ensembles and rank-normalised R-hat (replaces the 0089 statistic)

Date: 2026-12-24 (UTC 18:12). Status: proposed.

## Problem (lesson L45; research reports/Vic A2 A3 C1 remediation.md)
0089 computed split-R-hat across the walkers of one emcee ensemble. Walkers of one ensemble are not independent chains (emcee
documentation, "Autocorrelation analysis"), and with 96 half-walker chains a well-mixed run sits near R-hat 1.02 when the
50-tau rule first passes, so it fails 1.01 on Monte Carlo noise alone: 11 of the 16 "unconverged" 0089 fits had R-hat
1.010-1.025. The other 5 were real mixing failures (posterior reaching grazing b). The code also counted a fit as converged
if it met the old rule OR the new one (44/60); by 0089 alone 27/60.

## Rule (vic/physfit.py conv="v3"; code first committed in d666f6e by mistake, L47; tail-ESS call fixed after)
K = 4 independent ensembles (24 walkers each), started at the 4 best optima of the multi-start search that differ in b by
> 0.05 (repeats of the best if fewer); each runs until it is longer than 50 of its own autocorrelation times; draws are
taken after 2 tau, thinned by tau. Converged when the rank-normalised split-R-hat across the 4 ensembles is <= 1.01 and bulk
and tail ESS (5% and 95% quantiles) are >= 400 for t0, dP, Rp/R*, b and log density (Vehtari et al. 2021 sec. 3-4, ArviZ
1.4.0). Max 40,000 steps per ensemble. A fit that does not converge is reported as not converged, and its numbers are not used
for any decision.
Smoke test (simulation 0 of the old draw): converged, R-hat 1.0008, ESS bulk 5,141, tail 4,928, 8,000 steps, 8 min.

## Pass marks for C1 (fixed now, before the draw is run)
Fresh draw: 60 simulations, C1_SEED_BASE = 20280101 (the 0079/0089 draws used 20270101; no truth shared), same generator.
1. Coverage on converged fits: Rp/R* 68%, b 95% and density-ratio 95% each inside the 99% binomial acceptance band.
2. Convergence: >= 54 of 60 fits converge (90%).
3. Every non-converged fit is labelled so wherever a fit is shown.
Tool hashes (sha256, first 16): physfit.py b7b7c53780e56417, c1_sbc.py 22634cb656af8490.

## Result (2026-12-24 ~20:45 UTC): mark 2 FAILS; draw stopped
34 of 60 simulations done on the second machine: 27 converged, 7 did not (sims 9, 11, 12, 14, 16, 17, 30); the mark allows at most
6 of 60, so it cannot be met. The failures are the 50-tau precondition never being reached (L52). Draw stopped to free capacity;
partial results kept (~/m3/c1v3/partial.jsonl). C1 is graded under 0103 (fresh draw, seed base 20290101).
