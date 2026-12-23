# 0035 The star queue never runs dry

Date: 2026-12-16 (UTC). Status: accepted.

Cause: the target list held only stars with 2-minute data (554,930). All were searched by 2026-12-16 07:53 UTC and nothing added more.

| Part | What it does |
|---|---|
| `vic/feeder.py` | queues 72 h of work from the first tier that still has stars |
| Tier 1 | TESS-SPOC full-frame stars: G < 14, parallax/error > 5, log g > 3.6, contamination < 0.5 |
| Tier 2, 3 | other full-frame stars with Tmag < 13.5, then the rest |
| Tier 4 | stars searched before `feeder.research_before`; for a gated change of the search rules |
| Missing files | stars without files are tried again after 30 days |
| Probe `queue` | fails with less than 24 h of work; the supervisor then starts the feeder (at most every 30 min) |
| Nothing left | critical incident; the truth campaign keeps the GPU busy |

Data: MAST's per-sector TESS-SPOC target lists (86 sectors, 4,044,338 stars, 3,549,272 of them never searched here) and the Candidate Target List 8.01, both as bulk files. New sector lists are picked up weekly.
New sectors for stars already searched were covered before: the weekly refresh and the new-sector check queue them again when a new 2-minute sector appears. For full-frame-only stars this is not done yet.
RUWE is not in the Candidate Target List, so the RUWE limit is not applied here; Gaia DR3 is checked later, in the review.

Result: gate 20261216T1533Z-b0a24bc6493b passed, every number equal to the baseline. Live since 2026-12-16 16:22 UTC; backup `vic-v3-20261216T162237Z.db`. The supervisor found the empty queue after 10 s and the feeder queued 330,696 stars 36 s after the restart. The daily report completed.

## Dry run on a private copy of the live data (2026-12-16)

- Pool: 3,922,926 stars; tier 1 2,392,944, tier 2 131,116, tier 3 1,398,866. 1,317,533 of tier 3 are not in the Candidate Target List: no magnitude or radius, so they come last.
- One run queued 345,261 stars (72 h at the last day's speed) in 18 s. Mean priority 0.055; the best 100,000 stars searched so far have 0.032.
- 150 of the 20,000 best queued stars searched: files for all 150, 2,462 sectors expected and 2,462 found, 22 signals, 1 CANDIDATE, no errors.
- Also in this release: the daily report no longer stops at an injection whose expected SNR is slightly negative.
