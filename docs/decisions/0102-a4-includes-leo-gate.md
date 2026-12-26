# 0102: A4 total loss includes the LEO-Vetter CANDIDATE gate; A3 counts a loss as a defect only behind an unmeasured check

Status: PROPOSED (2026-12-24 19:37 UTC). Amends 0091 (A4) and clarifies 0099 (A3). Not a loosening: A4's counted set grows.

## Problem
0091 measures A4 (total confirmed-planet loss) over the vet flags only (odd/even, secondary, variable-star, centroid). Decision
0085 (adopted after 0091) added a second planet-rejecting step: between red-noise SNR 8 and 20 a signal with any LEO-Vetter
false-alarm test (except chases) does not become CANDIDATE. Its planet loss was not in A4. A3 (0060) excuses losses to "a flag
that is itself validated (A4)"; the LEO tests were never measured as flags, so 0099 counted every LEO loss as a defect.

## Measurement (v5 population, release e92fa4f, docs/calibration/data/population_v5_e92fa4f.csv; rule_bench records)
| LEO test | CP/KP rejected (n = 1,285 found) | one-sided 95% upper | TFOP FPs (n = 971) | noise-only copies (n = 658) |
|---|---|---|---|---|
| invalid_transits | 19 (1.48%) | 2.16% | 1.9% | 65.0% |
| sinusoidal | 12 (0.93%) | 1.51% | 7.3% | 9.4% |
| chi | 7 (0.54%) | 1.02% | 0.6% | 14.3% |
| bad_fit | 6 (0.47%) | 0.92% | 0.9% | 23.6% |
| non_unique | 6 (0.47%) | 0.92% | 2.6% | 37.7% |
| dmm | 4 (0.31%) | 0.71% | 0.1% | 6.4% |
| unphysical_duration | 3 (0.23%) | 0.60% | 21.3% | 38.6% |
| single_event, data_gapped, asymmetric | 2, 2, 1 | <= 0.49% | <= 0.4% | 1-48% |
The false-alarm tests are aimed at non-astrophysical signals (Kunimoto et al. 2025): their value shows on the noise-only copies
(rule_bench null, ~/rule-root-0085), not on TFOP FPs, which are real astrophysical signals.

A4 over vet flags only: 39/1,306 = 2.99% (upper 3.88%) -> PASS. Including the LEO gate: 60/1,306 = 4.59% (one-sided bounds
3.68-5.66%) -> UNRESOLVED (upper bound above 5%, lower below).

## Decision (proposed)
1. A4's total counts every planet-rejecting step: vet flags AND the LEO gate. Each LEO test is reported with its own planet rate
   and bound (0091's per-flag review trigger: upper bound > 2% -> review; invalid_transits at 2.16% is under review).
2. A3: a strong planet lost to a check whose planet rate is measured this way (A4 table) is a loss to a validated flag (0060's
   A3 wording) and is listed with that rate; a loss behind an unmeasured check, or a pipeline defect, counts as a defect.
3. Grade again on the 0097/0100 population runs before adoption.

## TOI-4512.01 (K2-174 b): cause shown
LEO's trapezoid duration 0.344 d (8.3 h) against the catalogue 6.42 h: the fold of 3-4 transits it receives (masked re-detrend
or not; ~250 ppm per 30-min bin) has no detrending shoulders; the free trapezoid widens into the noise (bins at -4 h and +5.5 h).
Expected circular duration for the TIC density (LEO input 1.74 solar): 4.2 h; q/trap_qtran = 0.50 < 0.6 -> FA. With the
catalogue duration the ratio would be 0.65 (passes). The physical-model duration (transit_dur 0.272 d = 6.5 h) agrees with the
catalogue. unphysical_duration loses 0.23% of planets (upper 0.60%) and is the sole false-alarm catch on 19 noise copies and 169
TFOP FPs: removing or loosening it is not justified by one planet.
