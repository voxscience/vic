# 0109: a star's newest search supersedes its earlier signals and their reviews

Date: 2026-12-24 (UTC 23:22). Status: PROPOSED.

## Problem
2026-12-24), the hunt stores the new signals next to the old ones. Only bit-identical re-detections reuse the old row
(decision 0047). Every other old row keeps its verdict, and its review keeps its status. So one object is counted, reviewed,
packaged and scored twice. L43 (12 GOLD cards = 6 objects) and the 47 duplicate packages retired for B4 on 2026-12-24 came
from this. No count, scorecard or export can be trusted after a re-search until it is fixed.

## Rule
1. When a search of a star is written (hunt.search_star, one transaction), every earlier signal row of that star that this
   search did not reproduce (decision 0047 reuse) is superseded:
   - signals.superseded_run is set to the new run id;
   - signals.superseded_verdict keeps the old verdict;
   - signals.verdict becomes 'SUPERSEDED'.
   Rows are never deleted (B3/B4: a reviewed signal is the source of its package; trigger m0009 stays).
2. A review of a superseded signal is superseded the same way: reviews.superseded_status keeps the old status, and
   reviews.status becomes 'SUPERSEDED'. Its package stays on disk until it is retired (moved to outbox-retired with a note, as for
   the 47 duplicates on 2026-12-24).
3. Code that selects by verdict or review status (review stage, deep, publish, counts, scoreboard, dashboard, scorecards) then
   sees only the newest search, with no change to its queries. Two queries that read every signal of a star (the review's
   other-signal check, review.py; the FFI difference image's other-signal mask, ffi_diff.py) skip superseded rows.
4. Migration m0010 adds the three columns. Rows written before it are untouched, until their star is searched again.

## Why this design
- Kepler and TESS catalogues work the same way. Each DR (Kepler Q1-Q17 DR25; SPOC sector and multi-sector runs) replaces the
  previous TCE list for a target. The previous list stays archived but is not counted (Twicken et al. 2016; Thompson et al. 2018;
  Guerrero et al. 2021 for TOI updates).
- Changing the verdict rather than adding a filter to every query is the smallest change that cannot be forgotten in a new
  query. The 50 queries that read signals all already select by verdict or status.

## Pass marks
1. Unit tests (tests/test_supersede_0109.py):
   - a re-search supersedes non-reproduced rows and their reviews;
   - a reproduced (0047) row stays current with its review;
   - other stars are untouched;
   - the history columns keep the old values;
   - running it twice changes nothing more.
2. The full suite and the v5.2 combined gate pass. The gate searches fresh roots, so supersession does not occur there; the
   regression marks must be unchanged.
3. Staged check before any live use: on a copy of the live database, re-search the 3,064 candidate stars. Each object then has
   exactly one current review row (B4 correlate on the staged copy).
