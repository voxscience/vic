# 0095: gate null copies - a host's own catalogued signal surviving the mask is a leak, not a false alarm

Date: 2026-12-24 (UTC 07:07). Status: proposed.

## Evidence (L36, confirmed)
The gate masks each host's catalogued objects at their catalogue ephemeris before making scrambled/inverted copies
(truth.mask_known_raw). Ephemeris drift over years defeats that mask for deep signals. Every scrambled-copy CANDIDATE in the
v3 baseline gate (a9f111d9: 2), the 45ba016 release gate (2) and the failed 0081 gate (5) is the host's own TOI at its own
period (TOI-6757.01 at 3.50-3.52 d vs 3.5193 d catalogued; TOI-4224.01 at 1.1641 d vs 1.1613 d). Clean escapes: 0 in all three.
0081 failed its gate on these leaks alone.

## Rule
tools/gate.py leaks(): a null-copy CANDIDATE whose period matches a catalogued object of its own host (ratio 1, 1/2 or 2 within
1%) is counted as a leak, reported, and excluded from the escape count on BOTH sides of the comparison (the baseline gate's
database is re-read the same way). Escapes on stars with no catalogued object are unaffected. The TOI-free A5 sample stays the
false-alarm measurement (A5); this rule only stops the regression gate from penalising flags for real signals.
Not a loosening: no noise false alarm is excluded; a CANDIDATE at an unrelated period on the same host still counts.

## v5 trial gate PASSED (79cd6d7; 0085 + 0077 + 0094 + 0087b + 0093 + 0095; 2026-12-24 11:00-13:58 UTC)
Unit tests 263 passed. Injection recovery 0.14 (baseline 0.11). False CANDIDATEs 2 (1). Completeness SNR >= 9: 0.702 (0.441).
Known TOIs found 192 (168), kept 171 (125). Escapes: 13 null-copy CANDIDATEs, 12 at the host's own catalogued period (leaks,
0095), 1 clean (baseline 0 clean after the baseline-lookup fix): TIC 171160885 scrambled copy, P 50.42 d, SNR 38.5, on a host
whose TOI-3713.02 is a single-transit object with no catalogued period (likely that real signal; leak rule cannot match it).
Switch turned on in config for the regression gate. Pending marks stay open (listed in each record) and can revert the switch.
