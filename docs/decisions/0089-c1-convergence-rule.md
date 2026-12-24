# 0089: C1 fit convergence by split-Rhat and effective sample size instead of "tau stable to 1%"

Date: 2026-12-24 (UTC 05:14, before the run). Status: proposed.

## Evidence
Simulation-based calibration of physfit (decision 0079, 60 simulations): interval coverage is correct (Rp/R* 68% 42/60, b 95%
56/60, density ratio 95% 57/60), but only 34/60 fits meet the stop rule "chain > 50 tau and the tau estimate changed < 1%".
Unconverged fits have tau ~ 380 steps and ran 40,000 steps (~100 tau): the 1% clause fails on the noise of the tau estimate
itself, not on poor mixing.

## Rule (fit option conv="v2"; C1 uses it once adopted)
Stop when the chain is longer than 50 tau (emcee documentation) and split-Rhat <= 1.01 (Gelman et al. 2013; threshold from
Vehtari et al. 2021 §4) and bulk ESS >= 400 (Vehtari et al. 2021 §4). Max 40,000 steps as before. Every fit records rhat_max,
ess_min and the rule used.

## Pass marks (fixed now)
Re-run the same 60 simulations (same seeds): (1) converged under 0089 >= 57/60 (95%); (2) coverage still inside the 99%
acceptance bands of 0079 for all three quantities. Then the 7 candidate fits are re-run and C1 is judged on them.
