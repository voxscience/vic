# 0018-0024 Phase 3: seven search switches

Date: 2026-12-15 (UTC). Status: proposed.

| Record | Switch in `[phase3]` | Change |
|---|---|---|
| 0018 | `wide_duration` | box durations 0.5-2.0 x the central transit, at most 10 h (now 0.3-1.6 x, at most 7.5 h) |
| 0019 | `sturges_detrend` | BLS spectrum minus medians in ceil(1 + log2 n) bins; the peak is picked from the result |
| 0020 | `pmax_stretch` | cap = half the longest run of data without a gap over 5 d, at most 40 d; a signal beyond the cap gets the verdict LONG, a track of its own. The search is not cut at the cap: a synthetic 30 d planet then came back as a 12 d CANDIDATE |
| 0021 | `alias_check` | P/2, 2P and 3P replace P when their delta chi-square is 5% higher |
| 0022 | `masked_redetrend` | the running median is taken again without the transit before refinement and vetting |
| 0023 | `quality_17087` | only cadences with a bit of 17087 are dropped (now any quality bit) |
| 0024 | `native_vet` | vetting on unbinned data with the same trend removed |

## Admission rule

A switch goes live only when its own trial gate shows, against the live rules on the same stars:
1. more injected planets recovered and more known TOIs kept (neither lower);
2. no more CANDIDATEs in scrambled and inverted copies;
3. no unexplained loss of a GOLD signal.

A plain gate then has to pass at the commit that turns the switch on. The release before it stays installed for rollback.

## Why 0022 matters

On TIC 29778632 the running median made a 7 h transit about 25% too shallow (765 instead of 1,012 ppm). It also lifted the points beside
the transits, which raised the noise floor of the inverted light curve from 5.9 to 8.3.

The review step (`review.py`, `verify.py`) uses the same filter and needs its own change and record.

## Results

One trial gate per switch, against the live rules (84 injections recovered, 125 of 210 known TOIs kept, 2 escapes).

| Switch | Injections recovered | Known TOIs kept | Escapes | Decision |
|---|---|---|---|---|
| `masked_redetrend` (0022) | 83 | 122 | 3 | not admitted: worse on all three; depth is corrected in the review step instead (0033) |
| `alias_check` (0021) | 84 | 125 | 2 | not admitted: changes nothing on these stars |
| `wide_duration` (0018) | 92 | 142 | 3 | promising; one more escape than the live rules, so it needs fresh stars before a decision |

Lost with 0022: TOI-3150.01 and TOI-6733.01 (the corrected depth makes them too large) and TOI-2214.01 (below the limits).
`wide_duration` regains 21 known TOIs and loses four: TOI-179.01, TOI-536.01 and TOI-6915.01 (not found) and TOI-7716.01 (below the limits).

These three gates are marked FAILED because of one unit test, not because of the numbers: the test left an empty file in the trial file
cache, and later runs read it instead of seeing the simulated outage. Fixed in `tests/conftest.py`; live v3 does not use that cache.

Last four gates (2026-12-15, commit 228b042, all unit tests passed):

| Switch | Injections recovered | Known TOIs kept | Escapes | Decision |
|---|---|---|---|---|
| `sturges_detrend` (0019) | 112 | 160 | 20 | not admitted: ten times the false alarms |
| `pmax_stretch` (0020) | 52 | 120 | 2 | not admitted: moves five long-period TOIs to the LONG track and gains nothing |
| `quality_17087` (0023) | 83 | 125 | 2 | not admitted: no gain |
| `native_vet` (0024) | 81 | 122 | 2 | not admitted: the centroid test rejects six more known TOIs |

## `wide_duration` on fresh stars: limits set before the run

Written 2026-12-16 15:33 UTC, before the first star. The gate (92 planets recovered against 84, 142 known TOIs kept against 125, 3 escapes against 2) chose this switch, so it cannot prove it.
`tools/trial_campaign.py` with `wide_duration` alone, its own database `state/gate/wide_duration.db`, stars that no gate uses, 4 injections and 12 scrambles per star.
It passes if all three hold, with at least 8,000 scrambled copies:

1. More injected planets than the live rules on the copies that the live campaign has searched too (expected SNR 9 and up).
2. False CANDIDATEs on those copies at most live + 2 sqrt(max(live, 1)).
3. False CANDIDATEs in all scrambled copies at most 0.5 per 1,000.
