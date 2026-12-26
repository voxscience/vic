# 0097b: re-fit the trend only after masking a transit-like signal; a repeat with < 3 transits demotes nothing

Date: 2026-12-24 (UTC 20:15). Status: NOT ADOPTED.
Replaces 0097 (development; not adopted, see below).

## Why 0097 fails
0097 population run (paired with ~/rule-root-popv5, 1,954 of 2,764 done at 20:00 UTC; tools/pop_grade.py): TFOP FPs reaching
CANDIDATE unchanged (7 gained, 7 lost); CP/KP reaching CANDIDATE 942 -> 931 (1 gained, 12 lost; one-sided McNemar p = 0.0017)
-> mark 1 FAILS. New A2 demotions: TOI-2119.01, TOI-3688.01. Cause (signal lists of the 12): in most cases the first signal
masked is stellar variability or a long-period systematic, not a transit. Masking the dips of a 1.4-d variable (TOI-455) or a
2.24-d variable (TOI-6004) and re-fitting a 1-day running median biases the trend high next to every gap; the next search finds
new dips at the same period (TOI-455: 1.3959 d again at rank 2, SNR 37.7). These use signal slots and make LEO non_unique fire.
The research basis for re-fitting (Wotan: mask in-transit points before detrending, Hippke et al. 2019 sec. 5.4; Kepler DV
removes the fitted transits before each multiple-planet search, Twicken et al. 2018) is about transits, not variability.

## Rule
1. The trend is fitted again after masking a signal only when that signal's verdict at that point is CANDIDATE, KNOWN or LONG.
2. A repeat-of-earlier-signal with fewer than 3 transits in the data demotes nothing (it is recorded). A periodic signal needs
   >= 3 transits to count (Kepler DR25, Thompson et al. 2018; LEO-Vetter invalid_transits, Kunimoto et al. 2025; decision 0099).
   Found on TOI-3688.01 (KP, hot Jupiter): the same 2P residual (SNR 9, 1-2 events) exists in the baseline run but its period
   ratio 1.99795 missed the 0.002 repeat tolerance; under rule 1 the ratio became 1.99801 and demoted the planet.

## Development evidence (seen while designing; disclosed; these 13 cannot grade the rule)
The 12 CP/KP 0097 lost plus TOI-1916.01, rule 1 only: 9 of 12 back to CANDIDATE with the baseline numbers; TOI-1916.01 stays
CANDIDATE (A2 fix kept); TOI-712.04 (FA:non_unique) and TOI-2319.02 (FA:bad_fit) stay WEAK (multi-planet systems: the re-fit
after masking a real planet changes the LEO verdict at SNR 10-16); TOI-3688.01 led to rule 2.

## Pass marks (fixed now, before the population run)
Population run on the 1,834 keys of ops/calibration/subset_0097b.keys (sha256 6b302ed93c0475f8): the v5 population stars
where a CANDIDATE, KNOWN or LONG signal, or a demotion, occurs in the baseline run. On every other star neither rule can act
(the search is identical until the first such signal), so their baseline results stand. Paired with ~/rule-root-popv5.
1. TFOP FPs reaching CANDIDATE: no significant rise (one-sided McNemar p >= 0.05); CP/KP reaching CANDIDATE: no significant
   fall (p >= 0.05).
2. A2 = 0 CP/KP demoted by a mask residual; A4 total flag loss (0091) upper bound <= 5%, also reported with the LEO gate (0102).
3. Trial gate and regression gate.
Tool hashes (sha256, first 16) at 1dd63a5: analyze.py a84a50dec14cba29, rule_bench.py 1e14a2753204cf34, pop_grade.py f1ff8e40d6235062.

## Result (23:07 UTC): NOT ADOPTED
Population run on all 1,834 pre-registered keys, paired with ~/rule-root-popv5 (tools/pop_grade.py; ~/m3/grade_0097b.json):
1. TFOP FPs reaching CANDIDATE 465 -> 474 (13 gained, 4 lost; one-sided McNemar p = 0.025) -> FAIL. CP/KP 1,234 -> 1,232
   (1 gained, 3 lost; p = 0.31) -> pass.
2. A2: TOI-1916.01 rescued, TOI-5082.01 newly demoted (re-detrending produced a mask residual at 2P on the same transits) -> FAIL.
The gained FPs had been demoted in v5 by repeat signals that 0097b's re-fit or its rule 2 removed (mostly broad dips that the
residual-window defect, see 0108, counted against them). A2 is pursued by 0108.
