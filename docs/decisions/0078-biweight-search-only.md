# 0078: biweight detrending for the search only; flags and false-alarm tests on the production light curve

Date: 2026-12-23 (UTC). Status: proposed.
only with `detrend_biweight_adaptive` on). Pass marks fixed before any run.

## Why

Decision 0070 (biweight for everything) passed marks 1a, 2, 4, 5 but failed validation mark 1b: TFOP false positives with any Vic
flag 118 -> 111 (secondary 57 -> 50, variable-star 52 -> 47). The detection gains (long-duration injections 83 -> 89, red-noise
factor down) come from the search light curve; the lost flags come from vetting on the flatter light curve. Kepler and TESS
pipelines likewise separate the detection light curve from the light curves used in DV and vetting (Jenkins et al. 2010 TPS vs DV;
Twicken et al. 2018 sec. 2).

## Change

With both switches on, the search runs on the biweight light curve; vet(), the uniqueness and LEO false-alarm tests run on the
1-day-median light curve, masked in step (vet.mask carries it).

## Pass marks

1. Development, tools/rule_bench.py planet mode (0066 CP/KP, full search) with RB_SEARCH_ONLY=1 against the production-detrending
   run of decision 0071 (same copies): CP/KP signals reaching CANDIDATE not fewer (one-sided McNemar p >= 0.05). At a fixed
   ephemeris the flags are the production flags by construction (vet sees the 1-day-median light curve), so 0070's mark 1b cannot
   fail here; TFOP FP flags are re-checked on found signals by the trial gate.
2. Long-duration injections (tools/longdur_bench.py, same construction as 0070): CANDIDATE not fewer than production.
3. Validation on the 0067 draw with the same two tests; trial gate passes.
