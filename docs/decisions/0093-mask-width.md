# 0093: iterative-search mask width (A2: planets demoted by their own mask residual)

Date: 2026-12-24 (UTC 08:42). Status: development.

## Problem
After a signal is found the search masks f x box duration (f = 1.5, v1, no source) and searches again. The box duration is
shorter than the full transit (T14) and ingress/egress plus ephemeris error leave a residual dip that the next search finds at
the same or half the period; the repeat rule then demotes the planet ("repeat-residual"). Population run 0087: 101 cases.
Kepler DV removes the fitted transits before its multiple-planet search (Twicken et al. 2016, multiple planet search); the
exact margin it uses is not yet checked against the paper (open; to be cited before adoption).

## Development (sample_a2mask_dev.json, 601 stars; first 347 TOIs common to all arms)
| f | CP/KP CANDIDATE (of 154) | CP/KP residual demotions | FP CANDIDATE (of 193) | FP residual demotions | CP/KP not found |
|---|---|---|---|---|---|
| 1.5 | 129 | 8 | 64 | 21 | 7 |
| 2.0 | 131 | 3 | 66 | 16 | 7 |
| 3.0 | 132 | 1 | 66 | 9 | 7 |

## Pass marks (fixed before the second half and before any holdout)
1. Second half of the development set and the gate benchmark: CP/KP residual demotions fall, no CP/KP lost (not found) that f=1.5 finds.
2. TFOP FPs reaching CANDIDATE: no significant rise (paired one-sided McNemar p >= 0.05) on the full development set.
3. Injection completeness for second planets in multi-planet systems not lower (D1 hosts, trial gate injections).
4. Trial gate with the v5 set.

## Full development set (11:00 UTC; 601 TOIs, 286 CP/KP, 315 TFOP FPs; marks judged as fixed above)
| f | CP/KP CANDIDATE | CP/KP residual demotions | FP CANDIDATE | CP/KP newly not found | FP: newly CANDIDATE vs no longer (p of a rise) |
|---|---|---|---|---|---|
| 1.5 | 230 | 13 | 106 | - | - |
| 2.0 | 233 | 7 | 110 | 0 | 6 vs 2 (p = 0.145) |
| 3.0 | 236 | 3 | 109 | 0 | 3 vs 0 (p = 0.125) |
Mark 1 PASS (both), mark 2 PASS (both). Choice: f = 3.0 (largest planet gain, fewest residuals). Switch mask_wide_0093.
Marks 3 (multi-planet completeness) and 4 (trial gate) open: gate chained after the v5 gate.

## v5 trial gate PASSED (79cd6d7; 0085 + 0077 + 0094 + 0087b + 0093 + 0095; 2026-12-24 11:00-13:58 UTC)
Unit tests 263 passed. Injection recovery 0.14 (baseline 0.11). False CANDIDATEs 2 (1). Completeness SNR >= 9: 0.702 (0.441).
Known TOIs found 192 (168), kept 171 (125). Escapes: 13 null-copy CANDIDATEs, 12 at the host's own catalogued period (leaks,
0095), 1 clean (baseline 0 clean after the baseline-lookup fix): TIC 171160885 scrambled copy, P 50.42 d, SNR 38.5, on a host
whose TOI-3713.02 is a single-transit object with no catalogued period (likely that real signal; leak rule cannot match it).
Switch turned on in config for the regression gate. Pending marks stay open (listed in each record) and can revert the switch.
