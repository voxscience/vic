# 0099: A3 scope and grading

Date: 2026-12-24 (UTC 17:24). Status: adopted.

## Decision
1. **Population.** A3 is measured on strong (red-noise SNR >= 12) CP/KP found at the right period with **at least 3 transits in
   the data**. Basis: an automated candidate needs >= 3 valid transits in Kepler DR25 (Thompson et al. 2018) and LEO-Vetter
   (Kunimoto et al. 2025, invalid_transits N >= 3); the trust-test completeness research recommended "N_tr >= 5 (or at least 3)"
   on 2026-12-24 before these results (reports/Vic trust test completeness.md, A3 section); the less restrictive 3 is chosen.
   Two-transit planets are not graded by A3; their recovery is reported separately (duo completeness) and a period-ambiguous
   DUO class for strong pairs is an open follow-up (TESS SPOC TCEs need 2 transits; Kepler and LEO need 3).
2. **A3 (defect test).** Every strong planet in that population ending below CANDIDATE is listed with a specific cause, and
   PASS requires 0 losses from an identified, fixable pipeline defect. A loss from a documented limit of a linear-ephemeris
   search (e.g. transit-timing variations larger than the transit duration) is listed with its evidence, not counted as a
   defect; any loss without a demonstrated cause counts as a defect.
3. **A3b (rate, new).** Fraction of that population ending CANDIDATE: target >= 95%, PASS if the one-sided 95% lower bound is
   >= 90% (decision 0069 style; research recommendation, same report). Published context: DR25 passed 93.5-96.1% at MES >= 10
   (Thompson et al. 2018 Fig. 8); LEO-Vetter 96.19% at SNR > 12 and >= 5 transits (Kunimoto et al. 2025 sec. 6.1).
Disclosure: the scope was set after the v5 population results were seen; it follows the earlier research recommendation
and is not tuned to them (the 3-transit choice keeps more planets in scope than the recommended 5).

## First measurement (v5 population run, release e92fa4f)
Strong CP/KP with >= 3 transits: 1,163 (4 without a transit count). A3b: 1,126 CANDIDATE = 96.82% (lower 95.84%) -> PASS.
A3 losses without a vet flag: 4 -> TOI-1916.01 (mask-residual demotion; root cause median trend, fixed by 0097, pending),
TOI-216.02 (large TTVs in a 2:1 resonant pair: a linear ephemeris invalidates half its transits, LEO new_MES 3.4 of 20.2 ->
listed as search limit), TOI-421.02 (FA:chi 6.4 < 7.8 in a two-planet system; cause under diagnosis -> counts as defect until
shown), TOI-4512.01 (FA:unphysical_duration: trapezoid duration 2.0 x the circular-orbit expectation for the TIC density
1.51 solar, which the LEO main-sequence input reproduces (1.74); cause not shown -> counts as defect until shown).
A3 therefore stays FAIL until 0097 is adopted and the 421.02 and 4512.01 causes are shown.
