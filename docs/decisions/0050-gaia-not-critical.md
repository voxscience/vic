# 0050: Gaia is not on the critical path

Date: 2026-12-22. Status: accepted.
path to the whole project"). No check or threshold changes; GOLD can never rest on a missing Gaia answer.

## Why
The ESA Gaia archive answered 503 or timed out for hours on 2026-12-21/22. A Gaia DR4 failure postponed every review (0028
switches dr4_radius/dr4_binary), so the review backlog grew, the reference strict yield dropped below the 0.70 floor, and the
regression gate (168 known-TOI reviews) could not finish. Meanwhile a failed Gaia DR3 radius lookup silently fell back to 1 Rsun.

## Rule
- Review: each Gaia lookup (DR4 star record, DR3 radius when the TIC has none, DR3 neighbours) gets 2 tries of 60 s. If Gaia does
  not answer, the review completes with the catalogue values and the fit records gaia_pending = [lookups that failed], with a
  warning in the package. Nothing is postponed.
- Evidence (S4): a planet whose Gaia DR4 or DR3 radius lookup is pending has no measured stellar radius yet: S4 "not measured",
  so it cannot be GOLD (and with 0046 a pending newer package does not decide).
- Recheck: every review run first retries up to 25 pending reviews if Gaia answers a probe query. Same status, reasons, star
  radius and neighbour count: the record is completed, deep results kept. Anything different: the new review replaces the old
  one and its deep checks are cleared, so they run again on the complete review.
- Gate: known-TOI reviews that ran without a Gaia answer are counted and shown in the report.
- TRICERATOPS takes neighbours from the TIC at MAST, not from Gaia: unaffected. Star-property refresh (sample.py) already retries
  later on its own.
Tests: tests/test_gaia_not_critical.py. With 0049 (kept answers), a star already looked up never needs Gaia again.
