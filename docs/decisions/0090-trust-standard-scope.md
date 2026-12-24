# 0090: B5 and C6 taken out of the scored trust standard (17 -> 15 tests)

Date: 2026-12-24 (UTC 05:58).
assistance (Claude). Status: ADOPTED. Amends decision 0060.

## What changes
- B5 (published-claims monitor) and C6 (independent review) are no longer counted. The trust standard is 15 tests; the freeze
  (0060) lifts when those 15 pass. Both stay listed as "deferred" in state/trust_status.json, with their recorded results kept.
- Why these two: neither can be done by the project alone now. B5 needs the Zenodo records, which are on hold; C6 needs a
  reviewer outside the project.

## What does not change
- C5 (open, clean, reproducible by script) stays: it is the means by which an outside expert can check any result.
  remove that.
- Results recorded for B5/C6 are kept, and they can be restored to the count by a later decision.
