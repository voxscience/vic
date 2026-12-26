# 0107: LEO-Vetter false-alarm tests gate only where false alarms occur; two tests that duplicate or never earn a stop dropped

Date: 2026-12-24 (UTC 22:24). Status: PROPOSED.
Amends 0085 (CANDIDATE rule: SNR_red > 20, or > 8 with no LEO FA test except chases; fill <= 0.15).

## Why (L55)
0085 adopted the LEO-Vetter false-alarm suite as one block. Judged test by test (v5 population, development half only, 909 CP/KP,
725 TFOP FP; tools/leo_gate_eval.py):
- FA:unphysical_duration stops 36 FPs alone and 1 planet (likelihood ratio FP-rate/planet-rate 50): a physical-consistency test.
- The noise tests (chi, bad_fit, non_unique, data_gapped, single_event, bad_shape) stop TFOP FPs and planets at similar rates
  (ratio 1.3-2.5), but they are what keeps false alarms out: on the 0085 fresh-noise copies (2,000 scrambled k=5,6 + 1,000
  inverted; independent of A5's copies) the gate stops 17 in-band noise signals, at red SNR 8.0-9.3 (15), 11.4 and 13.3.
  Above 13.3 no noise signal was stopped in 3,000 copies: there the noise tests only remove planets and astrophysical FPs, and
  astrophysical FPs are the grading stage's job (review, deep, TRICERATOPS), measured by B1/B2 (0060's division A5 vs B2).
- FA:invalid_transits (ratio 1.0: 5 planets, 4 FPs) fires mostly on 2-transit signals, which Vic's own calibrated transit-count
  rule (0094: < 3 transits flagged unless SNR_red >= 10) already judges; it overrides that rule. On the noise copies it never stops
  a signal that another test does not also stop. FA:dmm (1 planet, 0 FPs, never the sole stop on noise) likewise.

## Rule (fixed before the 0100 run's development table was produced)
CANDIDATE if fill <= 0.15, no flag, and: SNR_red > 20; or 8 < SNR_red <= 20 and FA:unphysical_duration does not fire and, if
SNR_red <= 14, none of the other LEO FA tests fire, ignoring FA:chases (0085), FA:invalid_transits and FA:dmm. A LEO error still
counts as not passed. 14 = the highest red SNR of any gated noise signal on the 0085 noise copies (13.3), rounded up.

## Pass marks (graded once on the sealed holdout of the 0100 population run, plus A5 on the release candidate)
1. Holdout CP/KP reaching CANDIDATE: reported (the rule can only add); A3 and A4 recomputed with LEO tests booked as causes (0102).
2. Holdout TFOP FPs reaching CANDIDATE: rise not significant (one-sided exact McNemar p >= 0.05), as earlier gate changes.
3. A5 on the v5.2 release candidate with this rule: PASS under its existing mark (scrambled 95% upper bound <= 4.1 per 1,000;
   inverted as 0060).
4. D1 recomputed offline from the recorded LEO tests of the graded D1 run; reported with and without 0107.
Then trial gate + regression gate (v5.2). Development preview (v5 population, development half, before 0100; computed with
tools/leo_gate_eval.py rule0107): CP/KP +5 (+1 with >= 3 transits; 4 of 5 rescued have 2 transits), FPs +6 (McNemar p = 0.016 on
development: mark 2 may fail on the holdout; the gain is mostly 2-transit planets that 0094 already admits).

## Holdout result (23:35 UTC; read once, tools/v52_eval.py on the full 0100 run, sha256 of the output 56266aa574917ac8)
Combined 0107 + 0108 against the 0100 run (the same searches without them):
| Part | TFOP FPs reaching CANDIDATE | CP/KP reaching CANDIDATE | A2 | A4 total loss (L55 ledger) | A3 strong, no cause |
|---|---|---|---|---|---|
| development (909 CP/KP, 726 FP) | 326 -> 298 (+5, -33) | 864 -> 868 (+5, -1: TOI-2202.01) | 0 | 35/909 = 3.85% (upper 5.07%) | 0 |
| **holdout (397 CP/KP, 315 FP)** | **144 -> 122 (+1, -23)**; p_rise 1.0 | **373 -> 375 (+2, -0)**; p_fall 1.0 | **0** | 17/397 = 4.28% (upper 6.35%) | 0 |
| whole population (1,306 CP/KP, 1,041 FP) | 470 -> 420 (+6, -56) | 1,237 -> 1,243 (+7, -1) | 0 | 52/1,306 = 3.98% (upper **4.99%**) | 0 |
Marks:
- 0107 mark 2 (holdout FP rise, p >= 0.05) PASS.
- 0108 mark 1 (A2 = 0 on holdout and whole population) PASS.
- 0108 mark 2 (FP no significant rise and CP/KP no significant fall) PASS.
- 0107 mark 1 (CP/KP reported) done.
- Marks 3/4 (A5 and D1 on the release candidate, combined gate) are pending.

A4 on the whole population passes its 5% mark by 0.01 percentage points (upper bound 4.99%). This is reported as a pass with no
margin, not as a comfortable one. TOI-2202.01 (SNR 133) is lost to unphysical_duration above SNR 20 (0108 ii); it is the one
planet that rule costs.
