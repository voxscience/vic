# 0012 A glitch filter that does not delete transits

Date: 2026-12-15 (UTC). Status: live since 2026-12-17.

## Problem

`prep.detrend` drops every point more than 30 sigma below the running median. On a quiet star a transit can be deeper than that.
In four strong injections checked by hand (decision 0011) it removed 61-86% of the in-transit points.

## Change

A run of consecutive low points is kept when it is at least 30 minutes long (three bins) and more than 0.5 d from a data gap.
Glitches last one or two bins, and ramps sit beside gaps. Everything else is dropped as before.

## Trial gate 20261215T0612Z (33d2ed3): passed

| Number | Baseline | Trial |
|---|---|---|
| C at expected SNR 9 and above (188 injections) | 0.441 | 0.479 |
| Planets recovered, all injections (500) | 84 | 91 |
| C at expected SNR above 100 (53) | 0.47 | 0.60 |
| CANDIDATEs in 488 scrambled copies | 2 | 2 |
| CANDIDATEs in 100 inverted copies | 0 | 0 |
| Known TOIs found / kept, of 210 | 168 / 125 | 168 / 128 |
| Known-TOI review passes, of 168 | 146 | 149 |
| GOLD / SILVER / BRONZE | 1 / 24 / 29 | 1 / 24 / 29 |

The gain is 7 injections on the same 100 stars, so its size is uncertain. No number got worse.

## Cost

Deep eclipses of binaries are kept as well. They still meet the radius, odd-even and secondary tests.

## Recommendation

Accept. Stars searched before the change keep their old result until they are searched again.

## Combined trial gate (2026-12-15, commit 2bca8dd, with 0012, 0013 and 0015 on): passed

| Measure | Live rules | Trial |
|---|---|---|
| Injected planets recovered, expected SNR 9 and up | 0.44 | 0.59 |
| Known TOIs found, of 210 | 168 | 195 |
| Known TOIs kept as CANDIDATE | 125 | 157 |
| CANDIDATEs in scrambled and inverted copies | 2 | 2 |
| GOLD, SILVER | 1, 24 | 1, 24 |

Report: `docs/gate/20261215T1456Z-2bca8ddb373d-trial-fpp_tier_only-pink_sde_gate-transit_safe_filter.md`. The SDE limit of `pink_sde_gate` was chosen on these stars, so it still has to pass on fresh ones.
