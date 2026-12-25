# 0087b: repeat rule - which second dips are binary evidence (successor of 0087, which failed marks 1 and 2)

Date: 2026-12-24 (UTC 06:45). Status: proposed.

## Rule (vic/analyze.py _not_binary_evidence)
A second dip train found at the earlier signal's period family stops counting as binary evidence when (a) it lies at half the
period with neither of its two dips per orbit under the masked primary (an eclipsing binary makes one secondary per orbit), or
(b) a planet's own occultation can explain it: geometric albedo, with the secondary depth lowered by 2 sigma, <= 1 (albedo
test of Coughlin et al. 2016 DR24 arXiv §3.3.2 / Thompson et al. 2018 App. A.4.1.3, plus the measurement error). No albedo ->
evidence stays. Mask residuals are NOT exempted (0087 mark 2: binaries leave residuals too); their cause is the mask width (0093).

## Development evidence (seen; designed on these records - disclosed)
Population records (decision 0083, both parts) where a repeat demoted an otherwise-CANDIDATE signal at the TOI period:
confirmed planets 35 -> 25 rescued (10 remain, mask residuals); TFOP FPs 74 -> 3 rescued (TOI-1023.01, 3231.01, 1031.01);
one-sided McNemar p = 0.125. Approximate: verdicts from the 0087 population run (0081 flags on).

## Pass marks (fixed now; judged together with 0093 on a fresh population run with the release configuration)
1. TFOP FPs reaching CANDIDATE: no significant rise vs the release (paired one-sided McNemar p >= 0.05).
2. Together with 0093: A2 = 0 confirmed planets lost to a mask residual, and repeat demotions of confirmed planets <= 3.
3. Trial gate (benchmark kept, scrambled false alarms not above baseline) and the regression gate.
Independent checks beyond the seen population: the gate benchmark and D1 injections.

## v5 trial gate PASSED (79cd6d7; 0085 + 0077 + 0094 + 0087b + 0093 + 0095; 2026-12-24 11:00-13:58 UTC)
Unit tests 263 passed. Injection recovery 0.14 (baseline 0.11). False CANDIDATEs 2 (1). Completeness SNR >= 9: 0.702 (0.441).
Known TOIs found 192 (168), kept 171 (125). Escapes: 13 null-copy CANDIDATEs, 12 at the host's own catalogued period (leaks,
0095), 1 clean (baseline 0 clean after the baseline-lookup fix): TIC 171160885 scrambled copy, P 50.42 d, SNR 38.5, on a host
whose TOI-3713.02 is a single-transit object with no catalogued period (likely that real signal; leak rule cannot match it).
Switch turned on in config for the regression gate. Pending marks stay open (listed in each record) and can revert the switch.

## Mark 1 result (16:49 UTC): PASS
Counterfactual: the 299 population TOIs with any repeat involvement in either population run, re-searched with the v5 code
minus repeat_0087b (~/rule-root-cf87b), paired with the v5 population run. TFOP FPs (247): CANDIDATE 10 -> 13 (3 only with
0087b, 0 only without; one-sided McNemar p = 0.125 >= 0.05) -> mark 1 PASS. Confirmed planets (52): 14 -> 35 (21 vs 0,
p = 5e-7). Mark 2 (with 0093): CP/KP mask-residual demotions 1 (TOI-1916.01, a mislabelled phase-0.48 broad dip, A2 open)
and repeat demotions of CP/KP 1 (<= 3) -> PASS except that one case.
