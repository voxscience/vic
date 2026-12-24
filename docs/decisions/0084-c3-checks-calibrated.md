# 0084: C3 transit-level checks calibrated on confirmed planets (detrending floor, native-cadence timing, error scale)

Date: 2026-12-23 (UTC; written 22:52, before the native-cadence result is read).
Status: proposed. Evidence: decision 0083 C3 section; lesson L32.

## Problem (population 0083, 1,384 CP/KP)
- Second detrending (wotan biweight) "disagrees" (> 3 sigma) with Vic's depth on 22% of confirmed planets: the formal errors
  carry no detrending systematic; median relative difference of the failures 11.5%.
- O-C constant-period test calls a timing variation (p <= 1e-3) on 47% of testable confirmed planets; reduced chi2 median 2.6.

## Changes (each chosen on the development part only)
1. Agreement error = sqrt(err_vic^2 + err_wotan^2 + (f * depth)^2), f fixed on dev as the smallest of {0.05, 0.10, 0.15}
   with dev failure upper bound <= 2% (dev: f = 0.10 -> 1.5%, upper 2.3%; f = 0.15 -> 0.8%, upper 1.5%: f = 0.15 chosen,
   because 0.10 does not meet the bound on dev). Depth differences of this size between detrenders are documented (Hippke et
   al. 2019 §4).
2. Transit times measured on the native 2-minute light curve (10-minute bins smear ingress and egress).
3. Timing error scale s: the smallest of {1.0, 1.5, 2.0, 2.5, 3.0} for which the dev false-variation rate upper bound <= 2%;
   if none qualifies, the O-C test is reported as "not calibrated" and is not used for any grade (honest failure).

## Pass marks (fixed now)
Judged on data not used here (the C3 holdout is spent): the CP/KP of the next population draw (TOIs confirmed after the
0083 freeze) and the B2 sample. Each check fails <= 2% of CP/KP (one-sided 95% upper bound). Until then C3 is UNRESOLVED.

## Development result (23:42 UTC; dev CP/KP only, 965 measured, 650 timing-testable; ~/m3/c3pop2, commit c800bdf)
- Detrending floor: f = 0.15 -> 8/965 fail (0.8%, upper 1.5%): meets the rule; f = 0.15 fixed.
- Native-cadence timing lowers the excess (reduced chi2 median 2.56 -> 2.14; false variation at scale 1: 47.6% -> 40.6%) but no
  scale in {1 ... 3} meets the bound (scale 3: 21/650 = 3.2%, upper 4.6%). By the rule fixed above, **the O-C test is "not
  calibrated" and is not used for any grade**; it is shown on sheets labelled as such. Part of the tail may be real: confirmed
  multi-planet systems include true timing variations, so a CP/KP label does not make every timing signal false.
- Next learning loop (not yet decided): per-transit errors from a fit including a local slope and spot-crossing tolerance
  (Holczer et al. 2016 §3 handle outliers with a robust fit); compare against the published TTV catalogue to separate real TTVs.
