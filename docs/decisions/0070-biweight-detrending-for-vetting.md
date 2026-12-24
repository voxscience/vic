# 0070: adaptive biweight detrending (0006 switch) re-trialled for vetting accuracy, not only recovery

Date: 2026-12-23. Status: proposed.
Research: reports/Vic trust tests professional methods.md (private), change 4; lessons L16, L17.

## Problem (measured)
- Vic detrends with a fixed 1-day running median (v1). Decision 0006 built a wotan biweight with an adaptive window (longest of
  0.5-2.5 d that keeps 3 x the longest possible transit and does not inflate scatter > 10%) and left it OFF because recovery was
  neutral (paired n = 60). It was never judged on vetting.
- Development diagnostic (0066 sample only, ~/m3/a4/leo_detrend_diag.jsonl): on the 21 confirmed planets that LEO-Vetter's
  secondary test flags on Vic's light curves, median red-noise factor F_red 1.95 with the 1-day median; 14 of 21 above LEO's 1.8,
  where LEO forces its MS4 condition true. With a biweight of max(3 T14, 0.5 d): median 1.21, 2 of 21 above 1.8, flags 21 -> 10.
- Flags that use white-noise errors (odd/even, secondary, variable-star; A4 FAIL) are sensitive to the same red noise.

## Method (published)
Robust time-windowed biweight, window ~3 x transit duration (Hippke et al. 2019, AJ 158 143, sec. 3-4: best of the methods
benchmarked); LEO-Vetter and QLP detrend with robust filters / splines of sub-day to ~1 d scale (Kunimoto et al. 2025;
Huang et al. 2020). The switch and code exist (0006); nothing new is tuned here.

## Pass marks (all must hold; development, then trial gate, then independent validation)
1. Development, paired on the 0066 sample (tools/flag_bench.py paired_all, FLAG_LEO=1), switch off vs on, same light curves:
   a. confirmed planets (CP/KP) with any Vic flag: not more with the switch on (McNemar exact one-sided p >= 0.05 for an increase);
   b. TFOP false positives with any Vic flag: not fewer (McNemar exact one-sided p >= 0.05 for a decrease);
   c. per-flag counts both ways reported with 95% intervals (0069); LEO tests reported both ways (feeds 0067).
2. Trial gate (VIC_TRIAL_SWITCHES=detrend_biweight_adaptive): confirmed planets (CP/KP) kept >= baseline (44); scrambled
   false CANDIDATEs not above baseline by the 0069 rule; injection recovery not lower (McNemar, as 0006).
3. Independent validation: the 0067 draw (sample_flagval_0067, sha256 bd59a8f5..4ce3), paired as in 1, same marks a and b.
Any failure: switch stays OFF and the failure is recorded. The 0058 and 0062 blind runs are not affected (release code).

## Amendment 2026-12-23 ~07:00 UTC (before any 0070 result was read; research round 2, timing_and_detrending.md)
Reported alongside the pass marks, not deciding them (no mark is added or changed): per-star paired difference in F_red
(Wilcoxon signed-rank; Pont et al. 2006 red-noise model), and recovered vs injected depth on the trial gate's injections (depth
preservation; Hippke et al. 2019 keep ~98% of transit flux at window 2.2 x T14). A neutral McNemar result on recovery is not read as
equivalence (Dietterich 1998); the non-inferiority margin used is the gate's existing rule. If 0070 is adopted, flag thresholds are
re-derived for the new detrending on the development set and judged with it on the 0067 validation draw (Kepler DR25 kept separate
thresholds per detrending, Thompson et al. 2018).

## Amendment 2 (2026-12-23 ~08:00 UTC): defect found by the trial gate's unit tests; pass mark 4 added before it is run

Results already seen (recorded here so nothing is hidden): development run 1a PASS (CP/KP with any Vic flag 33 -> 29; 0 new, 4
cleared; one-sided p = 1.0), 1b PASS (TFOP FPs with any flag 108 -> 108; p = 0.62); F_red median 1.39 -> 1.16 on CP/KP. Trial
gate on 432d4c1: CP/KP kept 45 (baseline 44), injections as CANDIDATE 12 vs 11 of 100, scrambled 1 of 97 (same as baseline),
completeness SNR >= 9 0.594 vs 0.585, escapes 2 = 2. The gate FAILED on unit tests: 3 tests of tests/test_v3_phase3.py fail only
with this switch on. Diagnosis:
1. `prepare` returned early in the biweight branch, skipping the native-cadence and slow-detrend attachments (both switches are
   off in production, so the trial was not affected; latent bug). Fixed: the biweight replaces only the detrend step.
2. `prep.redetrend` (decision 0022: re-fit the trend without the transit points) returned the light curve unchanged for the
   biweight, and the window chooser may pick 0.5 d: a 9-h synthetic transit kept 2e-5 of its 3e-3 depth. Fixed: redetrend fits
   the same biweight and window to out-of-transit points (wotan transit masking, Hippke et al. 2019 sec. 3). The re-fit runs only
   under switches that are off in production (masked_redetrend 0022, review_redetrend 0033), so the trial did not use it; the
   risk that remains is the short window itself erasing long transits before detection, which pass mark 4 measures.
These are defect fixes, not tuning; no pass mark or threshold changes. Because the trial ran on defective code and its benchmark
holds few long transits, adoption now also needs:
4. **Long-duration injections** (tools/longdur_bench.py, frozen 0063 flow hosts, own seed stream "longdur", P 8-25 d, b <= 0.3,
   expected box SNR 20): CANDIDATE recovery with the switch on not lower than off (one-sided exact McNemar p >= 0.05 for a
   decrease), for all copies and for T14 >= 6 h.
5. The trial gate rerun on the fixed code, judged by pass mark 2 unchanged, with all unit tests passing.
Then pass mark 3 (validation on the 0067 draw) as before.

## Result of pass mark 3 (validation, 0067 draw), 2026-12-23 ~19:20 UTC: FAIL -> not adopted

1a PASS: CP/KP with any Vic flag 43 -> 37 (1 new, 7 cleared; one-sided p = 0.996 for an increase). 1b FAIL: TFOP FPs with any flag
118 -> 111 (1 new, 8 cleared; one-sided p = 0.020 for a decrease); mostly secondary 57 -> 50 and variable-star 52 -> 47. F_red
median on CP/KP 1.41 -> 1.19. Marks 2, 4, 5 had passed (gate 0070c, long-duration injections). By the pre-registered rule the
switch stays off. Next iteration (new decision, fresh sample): the biweight for the search light curve, the flags on the
production light curve, so detection gains do not come with fewer flags on false positives.
