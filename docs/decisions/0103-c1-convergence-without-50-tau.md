# 0103 C1: convergence decided by R-hat and ESS alone, longer runs (PROPOSED)

Date: 2026-12-24 UTC. Status: PROPOSED.

## Problem
In the 0098 draw (second machine, 17 of 60 done at 19:30 UTC) simulations 9 and 16 ended "not converged" with R-hat inf and ESS 0:
the R-hat/ESS check never ran. 0098 computes R-hat only after every ensemble is longer than 50 of its own autocorrelation
times; with tau of about 950 and 1,330 steps that needs 47,500-66,500 steps, beyond the 40,000-step cap. The 50-tau rule is
emcee's advice for a reliable tau estimate (emcee docs, "Autocorrelation analysis"), not a convergence test; Vehtari et al.
(2021) define convergence by rank-normalised split-R-hat and bulk/tail ESS across independent chains, which 0098 already
computes.

## Change (switch: physfit conv "v4"; production fits keep their current rule until adopted)
- R-hat and ESS are computed after every block of steps once each ensemble's tau estimate is finite, on the second half of each
  ensemble thinned by its current tau (no 50-tau precondition).
- Same thresholds as 0098: rank-normalised split-R-hat <= 1.01, bulk and tail ESS >= 400 for t0, dP, Rp/R*, b, log10 rho.
- Cap 100,000 steps per ensemble (was 40,000).

## Development evidence (simulations 9 and 16 of the 0098 draw; used for development, so they cannot grade this rule)
- Sim 16 (b 0.70, Rp/R* 0.034): converged at 6,000 steps, R-hat 1.008, ESS bulk 899, tail 777; intervals cover the truth.
- Sim 9 (b 0.73, Rp/R* 0.085, noise 3.8 ppt): converged at 10,000 steps, R-hat 1.006, ESS 607/528, but to a grazing solution:
  b 95% interval 0.85-1.38 and Rp/R* 0.10-0.38 exclude the truth. All 4 ensembles agree, so this is a posterior (prior-volume)
  effect, not a sampler failure: a uniform prior on b and Rp/R* gives the grazing band large volume when the transit shape is
  noisy (Gilbert, Petigura & Kruse 2022, AJ 163, 70; Espinoza 2018, RNAAS 2, 209 for a parameterisation uniform over the
  physically allowed b-Rp region). Recorded as a known limitation; a parameterisation change would be a separate decision.

## Pass marks (fixed now, before any simulation of the fresh draw is run)
Fresh draw: 60 simulations, C1_SEED_BASE = 20290101 (no truth shared with the 20270101 or 20280101 draws), same generator.
1. Coverage on converged fits: Rp/R* 68%, b 95% and density-ratio 95% each inside the 99% binomial acceptance band.
2. Convergence: >= 54 of 60 fits converge (90%).
3. Every non-converged fit is labelled so wherever a fit is shown.
Tool hashes (sha256, first 16) at commit fe8d3a4: physfit.py 005d13bdb1bef3b4, c1_sbc.py 31e380704622770c.
Run: `C1_CONV=v4 C1_SEED_BASE=20290101 tools/c1_sbc.py run <out> <shard> <nshards> 60`.

## Result (23:37 UTC): mark 2 PASS, mark 1 FAIL -> C1 FAIL
Fresh draw seed 20290101, 60 simulations (40 here, 20 on the second machine; tool hashes match fe8d3a4). Report:
~/m3/c1v4/report.txt.
- Convergence: 59/60 converged (mark 2 >= 54) -> PASS. The 0098 precondition was the convergence problem.
- Coverage on converged fits (mark 1):
  | Quantity | Covered | Acceptance band | Result |
  |---|---|---|---|
  | Rp/R* 68% | 35/60 | 31-50 | PASS |
  | density ratio 95% | 52/60 | 52-60 | PASS, at the edge |
  | b 95% | 49/59 converged (50/60 all) | 52-60 | FAIL |
- Diagnosis (no tuning on this draw): the 10 b misses are 6 high-b truths (b 0.66-0.88) where the interval ends below the truth,
  with high density (the b-density degeneracy), and 4 truths at b < 0.02 just below an equal-tailed interval.
- Cause: the simulations draw their truths from a narrower distribution than the fit's prior:
  | Parameter | Generator | Fit prior |
  |---|---|---|
  | b | U(0, 0.9) | U(0, 1+Rp/R*) |
  | log10 rho | U(-0.7, 0.7) | U(-3, 3) |
  | Rp/R* | U(0.02, 0.12) | U(0, 0.5) |
  Simulation-based calibration is valid only when truths come from the prior the fit uses (Talts et al. 2018). The b-density
  degeneracy then lets the wide density prior pull high-b truths to low b (prior volume; Gilbert, Petigura & Entrican 2022).
- Remediation: decision 0110 (stellar-density prior from the catalogue, and simulations drawn from the fit's own priors).
