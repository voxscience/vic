# 0071: the LEO-Vetter false-alarm tests replace SDE >= 8 in the CANDIDATE rule

Date: 2026-12-23 (UTC). Status: proposed.
below were fixed before any 0071 measurement was run.

## Problem

The CANDIDATE rule (0013, `pink_sde_gate`) needs red-noise SNR > 10.5 and SDE >= 8 (or red-noise SNR > 30). SDE is a property of
the whole periodogram and falls as baselines grow (more independent frequencies), so strong signals on multi-sector stars fail it:
- 0070 long-duration injections: the rule (no flag) is the largest loss, 23-28 of 150 copies at a nominal SNR of 20.
- Calibration 0058: 11 of 60 confirmed planets stopped at search as "WEAK: no flag".
- 0068 replaced SDE with the model-shift uniqueness tests MS1-MS3 alone; scrambled false CANDIDATEs rose to 20.5 per 1,000 (vs 4.1).
Kepler DR25 and LEO-Vetter do not use SDE: a threshold-crossing event becomes a candidate only if it passes a suite of
false-alarm tests (Thompson et al. 2018, sec. 3.2-3.3; Kunimoto et al. 2025, sec. 4: weak, invalid_transits, bad_shape, non_unique,
chases, dmm, single_event, bad_fit, sinusoidal, unphysical_duration, asymmetric, chi, data_gapped).

## Change

New rule with `leo_fa_gate` on: fill (duration / period) <= 0.15 and (red-noise SNR > 30, or red-noise SNR > 10.5 and no
LEO-Vetter false-alarm test fires at its published default threshold), computed on the light curve the signal was found in. SDE is
recorded but no longer decides. The FP flags are untouched here (0067).

## Development measurement (tools/rule_bench.py; detrending: 0070 biweight on, since 0070 is in its last stage)

Both rules are evaluated on the same searches (offline, from stored signal metrics):
- D1 null: the 1,000 frozen A5 hosts, scrambled copies k = 3 and 4 (new permutations; k = 1, 2 were the A5 baseline): 2,000 copies.
- D2 planets: the 0066 development draw's confirmed planets with 2-min data (296): CANDIDATE at the catalogue period.
- D3 injections: the 0070 long-duration copies (150).

## Pass marks (to proceed to a trial gate; adoption also needs the gate and the 0067 validation draw)

1. D1: scrambled copies with a CANDIDATE under the new rule, judged by decision 0069 against 4.1 per 1,000: PASS required.
2. D2 and D3: CANDIDATEs not fewer than under the current rule (one-sided exact McNemar p >= 0.05 for a decrease), and reported.
3. Per-test firing rates on planets and on null signals reported; no threshold is changed from the LEO-Vetter defaults.

## Result of the development measurement (biweight on) and amendment, 2026-12-23 ~19:25 UTC

D1: 2 of 2,000 scrambled copies with a CANDIDATE under 0071 (1.00 per 1,000, upper 3.14) -> PASS; current rule 4 of 2,000
(upper 4.57, UNRESOLVED). D2: confirmed planets as CANDIDATE 245 -> 254 (10 gained, 1 lost) -> PASS. D3: injections 89 -> 95
(6 gained, 0 lost) -> PASS. LEO tests firing on matched planet signals: sinusoidal 7, non_unique 3, invalid_transits 3.
Amendment before the next run: decision 0070 failed its validation mark 1b, so the measurement is repeated with the production
detrending (1-day median; tools/rule_bench.py RB_BIWEIGHT=0, separate root), with the same pass marks; that result decides, and
the trial gate runs on the production detrending.

## Trial gate (leo_fa_gate on, commit da15cbc, production detrending), finished 20:15 UTC: PASSED

| Number | Production 45ba016 | 0071 |
|---|---|---|
| Known TOIs kept as CANDIDATE | 149 | 151 |
| of which TFOP CP/KP (56 in the benchmark) | 44 | 45 |
| Completeness, expected SNR >= 9 | 0.585 | 0.590 |
| Injections recovered as CANDIDATE | 11 | 11 |
| Scrambled copies, CANDIDATEs per 1,000 | 4.10 | 4.10 |
| Inverted copies | 0 | 0 |

No regression; unlike 0068 (uniqueness tests only: 20.5 per 1,000), the full false-alarm suite keeps the noise rate at baseline.
Remaining before adoption: the re-measure on production detrending (D1-D3, running).

## Re-measure on production detrending (decisive per the amendment), 20:28 UTC: PASS on all three

- D1: 2,000 scrambled copies: current 2 (1.00 per 1,000), 0071 2 (1.00; upper 3.14 <= 4.1) -> PASS.
- D2: 0066 CP/KP reaching CANDIDATE 232 -> 250 (19 gained, 1 lost) -> PASS.
- D3: long-duration injections 83 -> 86 (6 gained, 3 lost; p = 0.91) -> PASS.
With the trial gate passed, one independent check before adoption (declared now, before running): D2 repeated on the 188 CP/KP of
the 0080 validation draw (tools/rule_bench.py planet mode, RB_PLANETS=sample_flagval_0080), pass if not fewer (p >= 0.05).

## Independent D2 (0080 draw, 185 of 188 CP/KP measured), 20:45 UTC: PASS -> ADOPTED

CANDIDATE current 147 -> 0071 155 (8 gained, 0 lost). All pass marks met: development, production-detrending re-measure, trial gate,
independent D2. Switch leo_fa_gate set true on v4-report-fix (enters W7). Trial gates started after this commit (0067, 0081, 0077)
run with it on as the base, so each measures its own switch on top of 0071; stated in their records.
