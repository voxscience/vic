# 0106: source of the too-large(EB?) radius limit; raising it evaluated and NOT proposed

Date: 2026-12-24 (UTC 21:05). Status: RECORD.

## Source of the current limit
vet.py flags `too-large(EB?)` when the implied radius sqrt(depth) x R* x 109.1 > 22 Earth radii. The value matches LEO-Vetter
(Kunimoto et al. 2025, AJ 170, 280, sec. IV.1: fail if Rp > 22 R_E, "generously high"), which gives no calibration for it. Other
published values: TESS Faint Star Search 30 R_E (Kunimoto et al. 2022); QLP triage 35 R_E (Guerrero et al. 2021); Kepler DR25
Robovetter no absolute radius cut, geometry only (Rp/R* + b > 1.04; Thompson et al. 2018 App. A.4.3). HAT-P-67b is 2.085 R_J =
23.4 R_E (Zhou et al. 2017), above the limit. Notes: research_notes/Vic D1 completeness remediation/radius_limit.md (private).

## Offline effect of 30 R_E on the v5 population (development part only is used for this judgement)
Radius reconstructed from BLS depth x TIC radius (approximate; the flag uses the fitted depth).
Development part: 3 KP rescued (TOI-1725.01, 839.01, 2014.01; implied 22.6-23.2 R_E); 9 TFOP FPs whose only flag is the size flag
would lose it (implied 22.4-26.2 R_E). The flag catches FPs densely just above 22 R_E.

## Judgement
Raising the limit trades 3 planets for 9 false positives at the search stage. It would move A4 (total loss, 0091) towards its
mark, which is exactly the case "never loosen a rule to reach a number" forbids. Not proposed. The limit now has a documented
source. Open alternative (not built): an uncertainty-aware size test (R* error from TIC) combined with the geometry test, judged on
FP catch as well as planet loss.

## Disclosure
The look printed sealed-holdout rows of the population table as well (L54). No change is made on this basis; the holdout result
for any future size-test proposal must state that these rows were seen.
