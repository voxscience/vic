# 0032 Count the points of a transit by the real cadence

Date: 2026-12-15 (UTC). Status: accepted.

## Defect

A transit counts when it has at least half of the 10-minute points that fit in it. Full-frame light curves of sectors 1-26 have one
point per 30 minutes, so no transit there can reach half. Those transits are left out of the transit count, the odd/even test, the two
halves and the red-noise SNR. The search for single dips has the same error. v2 had it too.

Examples: TOI-4259.01 17 transits counted instead of 24; TOI-3755.01 9 instead of 12.

## What it does not explain

In the live database 722 of 2,952 KNOWN signals and 4,581 strong WEAK signals have no counted transit at all. For KNOWN signals the
cause is the mask over the known planet: what is left is the edge of its dips (checked on TOI-5849.01: 0 with the mask, 15 without).
Of the WEAK ones 3,371 follow another signal or a known object on the same star. 1,210 are first signals with nothing masked. Several of these have 2-minute data only: there the outlier filter
(`r > -30 sigma`) has deleted the bottom of deep dips (TIC 380825087: 4 of 17 points left in each transit, all points left beside it).
That is the fault `transit_safe_filter` repairs (0012). `tools/cadence_sample.py` measures both switches on these stars.

## Fix

The expected number of points comes from the median spacing in each sector.

## Results

Trial gate (2026-12-15, commit 65b3bc6): passed, without a gain. Injections recovered 84 and 84; known TOIs kept 124 against 125 (TOI-2043.01 now fails
the odd/even test); escapes 2 and 2; tiers unchanged. The benchmark hardly tests 30-minute data, so `tools/cadence_inject.py` repeats the
comparison on 100 other stars that have it. The result is below.

`tools/cadence_sample.py`, 80 stars (2026-12-15), drawn from the live first signals that are strong but have no counted transit:

| Result for the star | now | `cadence_count` | `transit_safe_filter` (0012) | both |
|---|---|---|---|---|
| has a CANDIDATE | 1 | 2 | 0 | 2 |
| first signal too large, likely an eclipsing binary | 16 | 16 | 40 | 40 |
| first signal still without a counted transit | 44 | 37 | 18 | 12 |
| other WEAK | 7 | 13 | 5 | 9 |
| no signal | 12 | 12 | 17 | 17 |

No CANDIDATE in 80 inverted and 63 scrambled copies, with any setting. 31 of the 80 stars have 30-minute sectors. So half of these stars are likely
eclipsing binaries once their dips are whole. The 12 that stay without a transit have periods of 13 to 100 d. The two
CANDIDATEs with both switches (TIC 448313205, 17.73 d; TIC 61364526, 10.50 d) have no star size in our table, so the size test assumed 1 Rsun.
The one lost CANDIDATE is TIC 456841945 (0.94 d).

Both are spectroscopic binaries in Gaia DR4 at the same period (17.727 d and 10.502 d). The search tests therefore passed
two eclipsing binaries that only the Gaia check of record 0028 can reject: `dr4_binary` should go live together with
`transit_safe_filter`.

## Paired test (2026-12-15): a clear gain

`tools/cadence_inject.py`: 100 stars with 30-minute sectors that no gate uses, four injected planets and four scrambled copies each, searched with
and without the switch, with `transit_safe_filter` and `pink_sde_gate` on.

| | off | on |
|---|---|---|
| Injected planets kept as CANDIDATE, of 400 | 84 | 112 |
| of these, a third or more of the sectors at 30 minutes (144) | 24 | 39 |
| CANDIDATEs in 400 scrambled copies | 0 | 0 |

29 planets gained, 1 lost. Proposal: switch on after the Phase 1 rules, in its own release. Known cost: TOI-2043.01 fails the odd/even test.

## On its own, without the Phase 1 rules (2026-12-16): still a gain

The Phase 1 rules failed their fresh-star test, so the switch was tested again against the live rules: the same 100 stars, four injected planets each, 1,100 scrambled or inverted copies.

| | off | on |
|---|---|---|
| Injected planets kept as CANDIDATE, of 400 | 55 | 64 |
| False CANDIDATEs in 1,100 null copies | 0 | 0 |

10 gained, 1 lost (exact sign test: p = 0.012). No false alarm in 1,100 copies limits the rate to below 2.7 per 1,000 (95%), no better; the live rate is 0.2. The trial gate kept 124 known TOIs against 125 and 2 escapes against 2.

Release: gate 20261216T1625Z-9003c98bd190 passed (124 known TOIs kept against 125, 2 escapes against 2). Live since 2026-12-16 17:21 UTC; backup `vic-v3-20261216T171936Z.db`. The truth campaign uses the switch from then on, so
comparisons with the old rules must use live copies from before 17:19 UTC (`tools/fresh_compare.py` does).
