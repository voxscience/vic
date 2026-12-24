# 0075: deep-stage dispositions follow the published TRICERATOPS zones; deep "no grade" is never a single bucket

Date: 2026-12-23 (UTC). Status: proposed.
next blind calibration (B2), never on the 0058/0062 samples, which are already unblinded.

## Problem (measured on calibration 0058, release 45ba016, labels corrected by tools/calib_analyze.py 95e4bcd)

Of the 45 confirmed planets that reached the deep stage, 12 were demoted there (8 by TRICERATOPS, 4 by the difference image); of
the 21 TFOP false positives, 20 were. The deep stage demotes unless FPP < 0.5 **and** NFPP < 0.001 (vic/deep.py). Giacalone
et al. 2021 (AJ 161, 24, sec. 5) define three outcomes: validated (FPP < 0.015 and NFPP < 0.001), likely planet (FPP < 0.5 and
NFPP < 0.001), likely nearby false positive (NFPP > 0.1); everything else is unresolved, not a false positive. Vic treats the
unresolved zone as a demotion. On the stored 0058/0062 values (no rerun):

| Zone (Giacalone 2021) | Confirmed planets | TFOP FPs | 0062 EBs | 0062 false alarms |
|---|---|---|---|---|
| validated | 9 | 0 | 0 | 1 |
| likely planet | 22 | 1 | 0 | 1 |
| unresolved (now demoted) | 5 | 6 | 0 | 1 |
| likely FP (FPP > 0.5 or NFPP > 0.1) | 3 | 12 | 1 | 6 |

The unresolved zone does not separate planets from false positives here (5 vs 7), so keeping it would not change any top-tier
count (top tier requires the validated level, criterion A1). It changes what the pipeline claims: "demoted" asserts a false
positive the method did not find. TRICERATOPS also assumes the signal is astrophysical: 1 of 71 false alarms reached its validated
zone, so it cannot stand in for the false-alarm tests.

## Change (proposed)

1. Deep status from TRICERATOPS: DEMOTED only in the likely-FP zone; unresolved and likely-planet go to grading with the zone
   recorded (A1 already limits the top tier to the validated level).
2. Every deep outcome is stored and reported by kind (TRICERATOPS zone, difference image, noise floor, incomplete) - done for the
   analysis in 95e4bcd.
3. Difference image (4 confirmed planets demoted, offsets 5.0-19.9", 3.4-5.9 sigma, e.g. TOI-172.01): to be researched before
   any change (SPOC DV, Twicken et al. 2018 sec. 4; Kepler, Bryson et al. 2013) - not part of this record yet.

## Pass marks (fixed before any run)

On the next blind sample (B2): confirmed planets demoted at deep not more than with the current rule; TFOP false positives at top
tier not more (decision 0069 rule); zones reported per label. Regression gate unchanged.
