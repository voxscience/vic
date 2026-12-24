# 0064: remove coherent stellar variability before detrending (harmonic prewhitening)

Date: 2026-12-23. Status: proposed, behind switch `harmonic_prewhiten`.

## Problem (measured)
The A1 loss report (tools/loss_report.py) on gate 45ba016 gives a specific cause for all 61 known benchmark planets not kept.
Nine with box SNR 8-38 at their own period were never reached: on each star the search spent its signal slots and masked most
of the data on stellar variability at 0.6-1.4 d (6-17 h "transits", flag duration-vs-star, the same period found again and
again). Root cause: Vic detrends with a fixed 1-day running median (v1), which cannot remove variability faster than ~1 d.
Raising the slot limit would treat the symptom; the variability must be removed before the search.

## Method (sources)
- Kepler's Transiting Planet Search removes strong coherent oscillations before its adaptive wavelet filter
  (Jenkins et al. 2010, SPIE 7740; Jenkins 2002). This adopts that first step.
- Per sector, iterative Lomb-Scargle prewhitening: a peak is removed while its amplitude S/N >= 4 against the local residual
  amplitude spectrum (Breger et al. 1993 criterion) and its semi-amplitude >= the point-to-point noise ("strong" only);
  frequency refined on a fine local grid; all terms fitted jointly by iteratively reweighted least squares (Tukey biweight).
- Comb guard: a narrow periodic dip (transit or eclipse) spreads its power over many harmonics of similar amplitude;
  rotation does not. A frequency whose base f/m (m = 1-4) has >= 4 of its first 8 multiples at S/N >= 4 is a dip train and
  is never removed. This keeps short-period planets and binary evidence (eclipses, odd/even, secondaries).
- Detrending after it is unchanged (1-day median; decision 0006 biweight stays separate).
Unit tests (tests/test_prewhiten.py): rotation removed and transit depth kept (97%); 0.5-d planets keep >= 85% of depth;
a 5% eclipse train is protected (100%); a quiet star is untouched. Known limit: a planet at exactly twice the rotation
period is indistinguishable by frequency (depth kept 77% in the test).

## Development set (not evidence)
The 61 losses of gate 45ba016 were used while building the method (an earlier version kept 11 of them). They are a
development set and are not counted as evidence for adoption.

## Trial plan (pass marks fixed before the trial gate)
1. Trial gate (tools/gate.py, VIC_TRIAL_SWITCHES=harmonic_prewhiten) against baseline gate 45ba016:
   (a) known planets kept >= baseline 149 of 210; every planet kept by the baseline and lost by the trial listed with its cause;
   adoption requires net gain >= 3 and no loss caused by prewhitening itself without a physical reason;
   (b) injection completeness not lower than baseline by more than its binomial 95% interval;
   (c) false candidates on scrambled and inverted copies not above the A5 baseline (4.1 per 1,000; 0 per 100) at 95%.
2. Binary leakage, independent set: 100 stars from ops/calibration/tess_ebs_tics.txt not in any calibration sample
   (0058, 0062, 0063) or the benchmark, drawn with seed 20261226 and hashed before running: periodic CANDIDATE rate at
   the catalogue period with the switch must not exceed the rate without it (paired; McNemar exact test, one-sided 5%).
3. Then the flow calibration (0063) is rerun with the switch: F3/F4 must not get worse.
Adoption needs all of 1-3, then the regression gate on the release that carries it. A fail is recorded and the method revised.

## Amendment 2026-12-23, ~05:15 UTC (trial gate running; no trial result seen)
Learned from 0065: the regression benchmark is 73% unconfirmed PC, and binary evidence on PCs can be real. In the development
check, 3 of the 11 rescued objects were PCs previously stopped by secondary or odd/even flags (TOI-2888.01, TOI-5112.01,
TOI-2043.01). Prewhitening could be erasing binary evidence. Therefore:
- 1(a) is judged on the confirmed (TFOPWG CP/KP) benchmark planets: kept by the trial >= kept by the baseline; gains on PCs are
  reported but do not count, and every PC newly kept that the baseline flagged secondary, odd/even or centroid is listed.
- New step 2b: the 300 TFOP false positives of the 0066 flag benchmark are vetted at their catalogue ephemeris with the switch
  off and on (paired, same light curve): the share with at least one flag must not fall (McNemar exact, one-sided 5%), and no
  single flag's catch rate may fall by more than its paired 95% interval.

## Trial gate result (2026-12-23 05:27 UTC, commit b1d7ec5, docs/gate/20261223T0500Z-b1d7ec5d89b5-trial-harmonic_prewhiten.*)
| Check | Baseline 45ba016 | Trial |
|---|---|---|
| Confirmed (CP/KP) benchmark planets kept | 44 of 56 | 44 of 56 (pass mark: not lower; met) |
| PC/APC kept (reported, not counted) | 105 of 154 | 109 of 154: kept TOI-5043.01, 2888.01 (was secondary), 6318.01, 2043.01 (was odd/even), 4900.01; lost TOI-1434.01 (odd/even) |
| Injection completeness, expected SNR >= 9 | 110 of 188 (58.5%) | 110 of 191 (57.6%): unchanged |
| Scrambled / inverted false CANDIDATEs | 4.10 per 1,000 / 0 | 4.10 per 1,000 / 0: unchanged |
| Gate | passed | passed |
Step 2 (EB leakage): pass. Pending: step 2b (binary evidence on 300 TFOP FPs), step 3 (flow F3/F4).
Reading: the method does what it was built for on PCs, but gives **no gain on confirmed planets**. Unless 2b and the flow rerun
show a benefit without cost, the case for adoption is weak: the 12 confirmed planets the baseline loses are lost for other reasons.

## Step 2b result (2026-12-23 05:33 UTC): pass
228 TFOP false positives, vetted at the catalogue ephemeris with the switch off and on (same light curves): at least one flag
108 vs 107; lost 2, gained 1; McNemar one-sided p = 0.50. Per flag: odd/even 20 -> 18, secondary 50 -> 51, too-large 6 -> 5,
variable-star 57 -> 57, others unchanged. Binary evidence is not erased at the population level. docs/calibration/flagbench_0066_paired.jsonl
