# 0015 TRICERATOPS decides SILVER and GOLD only

Date: 2026-12-15 (UTC). Status: proposed.

## Change

A failed or missing TRICERATOPS result no longer makes a signal DEMOTED or INCOMPLETE. The number is still computed and stored, and
criterion A1 of decision 0008 still uses it for SILVER and GOLD.

## Measured on the stored reviews (read-only)

| Reviewed signals with deep checks | Count |
|---|---|
| DEMOTED by TRICERATOPS alone | 116 |
| of these, NFPP of 0.001 or more | 113 |
| of these, FPP of 0.5 or more with a good NFPP | 3 |
| DEMOTED by other checks as well or only | 62 |
| INCOMPLETE (no TRICERATOPS result) | 4 |

Of the 120 signals that would change, 114 have no earlier community report. With today's code each of those would get an outbox package.

## Risk

A high NFPP says a catalogued neighbour could cause the dip. Decision 0016 found real cases among current leads where one does.
Without TRICERATOPS and without a difference-image test, nothing would stop them.

## Recommendation

Accept for the VETTED tier, together with 0016 as the test for neighbours. Make outbox packages for SILVER and GOLD only. That last
rule is not built yet. Until it is, keep this switch off.

## Combined trial gate (2026-12-15, commit 2bca8dd, with 0012, 0013 and 0015 on): passed

| Measure | Live rules | Trial |
|---|---|---|
| Injected planets recovered, expected SNR 9 and up | 0.44 | 0.59 |
| Known TOIs found, of 210 | 168 | 195 |
| Known TOIs kept as CANDIDATE | 125 | 157 |
| CANDIDATEs in scrambled and inverted copies | 2 | 2 |
| GOLD, SILVER | 1, 24 | 1, 24 |

Report: `docs/gate/20261215T1456Z-2bca8ddb373d-trial-fpp_tier_only-pink_sde_gate-transit_safe_filter.md`. The SDE limit of `pink_sde_gate` was chosen on these stars, so it still has to pass on fresh ones.

## Shadow count on all leads (2026-12-16, `tools/vetted_shadow.py`)

VETTED as the council report defines it: passed the search tests, the review, the other deep checks and the difference image; TRICERATOPS not applied. 549,506 stars,
full-frame difference images (decision 0016) run for all 528 leads that nothing but TRICERATOPS had rejected.

| | Signals | Per 1,000 stars |
|---|---|---|
| New, VETTED | 114 (73 of them demoted today only by TRICERATOPS) | 0.21 |
| Image passed, other deep checks still waiting | 74 | 0.13 |
| Known planets and TOIs that pass the search tests (no image test run on them) | 290 | 0.53 |

Of the 286 signals with finished deep checks, 104 are off target and 68 undecided. Search completeness at expected SNR 9 and up: 3,311 of 8,177, 0.40.
Reliability: 4 false CANDIDATEs in 21,094 scrambled copies, so about 104 (28-267) of all 1,518 CANDIDATEs are expected to be noise. How many of them the review and the
image test remove has not been measured, so no R_FA for this tier yet: scrambled CANDIDATEs need to go through both first.
