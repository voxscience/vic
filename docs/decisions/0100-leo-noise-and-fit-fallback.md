# 0100: LEO-Vetter on noise-homogeneous input, and a fixed-b fallback when its transit fit does not converge

Date: 2026-12-24 (UTC 17:38). Status: development.

## Evidence (A3 loss TOI-421.02, diagnosed; seen while designing, disclosed)
(a) LEO-Vetter scales every single-transit SNR by one global white noise (leo_vetter main.get_SES_MES: err_SES uses sig_w, the
weighted std of the whole light curve), and its CHI test sums (SES - E)^2 / E over transits. TOI-421.02 has 25 transits in 5
sectors; one sector has 1,181 ppm per 10-min point against 307-345 ppm in the others. Its transits gave SES -9.8 and -5.9
(ordinary scatter divided by the quiet-sector noise), and CHI = 6.4 < 7.8. Without that sector: MES 12.9 -> 14.1, CHI 23.3.
Kepler TPS computes single-event statistics on whitened data, so each transit is scaled by its own noise (Jenkins 2002;
Jenkins et al. 2010); LEO's global scaling assumes stationary noise across sectors, which multi-sector TESS data break.
(b) Without that sector LEO's free-b transit fit stopped at lmfit's evaluation limit (14,000 calls, "could not estimate
error-bars") for this near-grazing small planet (archive b = 0.94, 2.6 R_earth); a non-converged fit sets transit_aic = NaN
and fails bad_fit. The fixed-b fits of LEO's own starting grid converged.

## Rule
(a) LEO-Vetter is given only sectors whose per-point noise is <= 2 x the star's median sector noise (NOISE_CAP = 2: such a
sector carries under 1/4 of a typical sector's inverse-variance weight; fixed now, not tuned). (b) If the free-b transit fit
does not converge, the best converged fixed-b fit (b = 0.1, 0.3, 0.5, 0.7, 0.9; one parameter fewer, so conservative against
the straight line) supplies transit_chisqr and transit_aic; stored as transit_fit_fallback = 1. Vic's own code calling
LEO-Vetter's public model class (no LEO-Vetter source copied; it is GPL-3.0).
TOI-421.02 with the rule: CANDIDATE (LEO FA none).

## Pass marks (fixed now, before any population result)
1. v5 population paired with ~/rule-root-popv5: TFOP FPs reaching CANDIDATE, no significant rise (one-sided McNemar p >= 0.05);
   CP/KP reaching CANDIDATE not significantly fewer.
2. A3/A3b (0099) not worse; A4 total flag loss upper bound <= 5%.
3. Trial gate and regression gate.

## Also diagnosed (no change here): TOI-4512.01 (= K2-174 b)
LEO unphysical_duration: its trapezoid duration is 8.3 h against the archive's 5.8 h (K2) / 6.4 h (TOI); Vic's detrended light
curve has +300 to +600 ppm shoulders within 4-10 h of the transit (running median fitted with the 6-h transit inside its 1-day
window), which widen the trapezoid. The existing masked re-detrend of the vet light curve (masked_redetrend, decision 0022)
halves the shoulders but LEO still fails it. Cause demonstrated; it remains an A3 defect (detrending) under 0099.

## Population result (23:35 UTC): mark 1 PASS
Full population run, 2,637 keys paired with ~/rule-root-popv5 (tools/pop_grade.py; ~/m3/grade_0100.json):
- TFOP FPs reaching CANDIDATE: 465 -> 469 (4 gained, 0 lost); one-sided McNemar p = 0.0625 >= 0.05. No significant rise -> PASS.
  The margin is thin: one more gained FP would fail.
- CP/KP: 1,234 -> 1,237 (3 gained, 0 lost).
- A2 unchanged (TOI-1916.01; addressed by 0108).
In the v5.2 candidate set.
