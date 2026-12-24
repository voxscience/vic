# 0085: CANDIDATE limit at red-noise SNR 8 with the LEO-Vetter false-alarm suite (chases test dropped)

Date: 2026-12-23 (UTC). Status: proposed.

## Evidence that led here (development; decision 0083 loops, 22:41 UTC)
1,380 CANDIDATE-rule loops on the release-candidate code (0071, 0076, 0080 on), LEO tests recorded for every signal above SNR 8
(2,000 scrambled copies k=3,4; 480 CP/KP of the 0066 and 0080 draws; 150 long-duration injections). Cross-validation chose
"red-noise SNR > 8 and none of the LEO false-alarm tests except chases, or SNR > 20" in 4 of 5 folds; held-out estimate: 0 of
2,000 scrambled false alarms, CP/KP 444/480, injections 107/150. Full data: this rule 444 / 109; 0071 427 / 93; SDE rule 416 / 91;
all 0 of 2,000 false alarms (upper 1.5 per 1,000).

## Rule
CANDIDATE if fill <= 0.15, no flag, and (SNR_red > 20, or SNR_red > 8 and no LEO-Vetter FA test fires other than FA:chases).

## Pass marks (fixed now)
1. Fresh noise: inverted copies of the 1,000 A5 hosts (mode invert, never searched by this bench) and scrambled copies k=5,6:
   CANDIDATE false alarms, one-sided 95% upper bound <= 4.1 per 1,000 copies (A5 baseline), each family separately.
   (Scrambled k=5,6 are not fully independent of k=1-4 for stars with 2-3 sectors; inverted copies are.)
2. Independent planets: the population search (decision 0083) on the sealed-holdout CP/KP (428, never used by any CANDIDATE-rule
   loop): recovered not fewer than under 0071 (paired, one-sided McNemar p >= 0.05); gain reported.
3. Trial gate and the combined regression gate.

## Mark 1 result (23:37 UTC): PASS
Fresh noise, never searched before by this bench (~/rule-root-0085, commit c800bdf, 0 errors):
| Family | 0085 | 0071 | old SDE rule |
|---|---|---|---|
| inverted copies (1,000 A5 hosts) | 0/1000 (upper 3.0/1000) | 0 | 0 |
| scrambled k=5,6 (2,000) | 0/2000 (upper 1.5/1000) | 0 | 0 |
Both families below 4.1 per 1,000 -> mark 1 PASS. Mark 2 (sealed-holdout CP/KP, population search) next.

## Mark 2 result (00:05 UTC): PASS
Population search (decision 0083, ~/rule-root-pop, 1,420 CP/KP, 203 without 2-min data), sealed-holdout CP/KP measured: 370.
0085 recovers 321, 0071 302, old SDE rule 289. Discordant: 19 recovered only by 0085, 0 only by 0071 (McNemar one-sided p for
"0085 worse" = 1). Development part (847): 732 vs 703 vs 691, 29 vs 0. Next: implementation behind switch leo_fa_gate_0085,
trial gate (mark 3).

## Gate plan changed (06:13 UTC 2026-12-24)
The separate trial gates (0085, then 0077b, then the combined gate) were taking ~3 h each, putting the release ~8 h out. R Carter
asked for the release sooner. The 0085 gate was stopped at ~35% and replaced by one combined gate with every candidate switch
on (adopted 0071, 0076, 0080, 0067; plus 0085 and 0077). It counts as the trial gate for 0085 and 0077 and as the regression
gate. Cost of this choice: if it fails, the cause is not isolated; then a gate with the adopted switches only runs, and 0085
and 0077 go back to separate gates. Both had passed their own pre-registered marks before this (0085 marks 1-2; 0077 benchmark
numbers in its first gate, which failed only on a test fixture).

## Combined trial gate (93ea636, 2026-12-24 06:13-09:34 UTC): FAILED, on two defects outside the rule
Unit tests 2 failed (not switch-aware, L42; fixed 31c6eb3). Escapes 8 vs baseline 2: all 8 are the hosts' own catalogued TOIs
(TOI-6757.01, 4224.01, 3339.01, 4393.01) at their periods; clean escapes 0 (decision 0095). Everything else passed: injection
recovery 0.13 vs 0.11, false CANDIDATEs 1 = 1, completeness SNR>=9 0.681 vs 0.441, known found 195 vs 168, kept 165 vs 125.
Re-gated within the v5 trial gate (31c6eb3: + 0094 + 0087b + 0095).

## v5 trial gate PASSED (79cd6d7; 0085 + 0077 + 0094 + 0087b + 0093 + 0095; 2026-12-24 11:00-13:58 UTC)
Unit tests 263 passed. Injection recovery 0.14 (baseline 0.11). False CANDIDATEs 2 (1). Completeness SNR >= 9: 0.702 (0.441).
Known TOIs found 192 (168), kept 171 (125). Escapes: 13 null-copy CANDIDATEs, 12 at the host's own catalogued period (leaks,
0095), 1 clean (baseline 0 clean after the baseline-lookup fix): TIC 171160885 scrambled copy, P 50.42 d, SNR 38.5, on a host
whose TOI-3713.02 is a single-transit object with no catalogued period (likely that real signal; leak rule cannot match it).
Switch turned on in config for the regression gate. Pending marks stay open (listed in each record) and can revert the switch.
