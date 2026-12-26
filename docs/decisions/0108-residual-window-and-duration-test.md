# 0108: residual window from the earlier signal (Robovetter DR25); LEO physical-duration test at every SNR

Date: 2026-12-24 (UTC 23:00). Status: PROPOSED.

## Why
A2 (0060): no confirmed planet demoted by a mask residual. v5 fails on TOI-1916.01 (P 1.888 d): a later 18.4-h broad dip at phase
+0.481 is labelled a "residual" because Vic's window, 1.5 x max(new, earlier duration) / P = 0.61 in phase, covers the whole orbit.
0097b (re-detrend after a transit signal) rescued it but newly demoted TOI-5082.01 the same way and let 12 TFOP FPs through
(p = 0.038, not adopted). Kepler DR25 Robovetter (Thompson et al. 2018 App. A.3.6; released source lines 605-624) calls a later
signal a residual only within 2.5 x the EARLIER signal's duration of its epoch. Research notes: reports/Vic A2 A3 C1 remediation.md
(private), fix (a): rescues 1916.01, lets 4 TFOP FPs through (1177.01, 1309.01, 1623.01, 2058.01), all exempted by 0087b.
Three of those (and 1177.01, 1309.01, 2058.01 again in the 0097b leak) fire LEO's FA:unphysical_duration at red SNR > 20, where
0085 applies no LEO test. That test is a physical consistency test (transit duration vs the star), not a noise test: on the v5
population development half, above SNR 20 it fires on 91 TFOP FPs (33 currently reach CANDIDATE) and on 2 CP/KP (1 CANDIDATE).
They were caught only by the residual-window defect.

## Rule (fixed before any 0108 result on the 0100 run)
(i) repeat_window_0108: a repeat is a residual iff period ratio 1 or 2 and |phase| < min(0.25, 2.5 x earlier duration / earlier
    period). Everything else unchanged (residuals still demote; 0087b second-dip exemption unchanged).
(ii) ud_all_snr_0108: FA:unphysical_duration stops a signal at every red SNR > 8 (with 0107: also above 20).

## Pass marks (sealed holdout of the 0100 population run, read once, offline from recorded signals; then the v5.2 gate)
1. A2 = 0 CP/KP demoted by a mask residual (holdout and whole population).
2. Combined v5.2 set (0100 + 0107 + 0108) vs the 0100 run: TFOP FPs reaching CANDIDATE no significant rise (one-sided McNemar
   p >= 0.05); CP/KP reaching CANDIDATE no significant fall (p >= 0.05).
3. A3 and A4 from tools/loss_ledger.py reported (0091 + 0102), development and holdout.
4. One combined gate for v5.2; A5 on the release candidate (adding a stopping test cannot raise false alarms).

## Development preview (v5 population development half, tools/v52_eval.py; no holdout row read)
0107 + 0108 vs v5: TFOP FPs reaching CANDIDATE 321 -> 295 (33 lost, 7 gained); CP/KP 861 -> 865 (5 gained, 1 lost: TOI-2202.01,
SNR 133, FA:unphysical_duration); A4 4.62% -> 4.18%. No development-half CP/KP is demoted by a mask residual in either version
(TOI-1916.01 is in the holdout).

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
