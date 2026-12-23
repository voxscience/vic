# Decision log

Every change to Vic's methods, thresholds or data sources is recorded here before it goes live:
what changed, why (evidence with sources), the gate result that accepted it, and the commit.
Entries are numbered and never edited after acceptance; a reversal is a new entry.

| # | Date (UTC) | Decision | Status |
| --- | --- | --- | --- |
| [0001](0001-council-review.md) | 2026-12-14 | Adopt the council report: measurement first, four gated phases | Accepted |
| [0002](0002-review-rules.md) | 2026-12-13 | Fix over-strict second-pass review rules | Accepted |
| [0003](0003-v2-infrastructure-and-truth-meter.md) | 2026-12-14 | Version 2 infrastructure and the truth meter (Phase 1, items 1-2) | Accepted, pending first gate baseline |
| [0004](0004-finding-sde-threshold.md) | 2026-12-14 | Finding: SDE threshold discards strong signals on sparse coverage; B false-alarm probability 0.005 | Finding; change proposed |
| [0011](0011-measurement-v3-and-vetted-tier.md) | 2026-12-15 | Measurement v3, the VETTED tier, LEO-Vetter in shadow, v3 operations platform | Proposed, pending gate |
| [0012](0012-transit-safe-glitch-filter.md) | 2026-12-15 | A glitch filter that does not delete transits | Proposed; trial gate passed; switch off |
| [0013](0013-red-noise-candidate-rule.md) | 2026-12-15 | Red-noise SNR in the CANDIDATE rule | Proposed; switch off |
| [0014](0014-reporting-format-and-dwarf-sample.md) | 2026-12-15 | One reporting format and the searchable-dwarf sample | Proposed; changes no verdicts |
| [0015](0015-triceratops-for-tiers-only.md) | 2026-12-15 | TRICERATOPS decides SILVER and GOLD only | Proposed; switch off |
| [0016](0016-ffi-difference-images.md) | 2026-12-15 | Difference images from full-frame cutouts | Proposed; shadow |
| [0017](0017-leo-thresholds.md) | 2026-12-15 | Tuned LEO-Vetter tests | Proposed; waits for scrambles |
| [0018-0024](0018-0024-phase3-search-switches.md) | 2026-12-15 | Phase 3: seven search switches | Proposed; every switch off |
| [0025-0027](0025-0027-extra-scores.md) | 2026-12-15 | Phase 4: ExoMiner++ lookup, RAVEN, own model | Proposed; shadow only |
| [0028](0028-gaia-dr4.md) | 2026-12-15 | Phase 5: Gaia DR4 binaries and star sizes | Proposed; shadow only |
| [0030](0030-duo-transit-track.md) | 2026-12-15 | Phase 5: two-transit track | Proposed; switch off |
| [0031](0031-tglc-faint-stars.md) | 2026-12-15 | TGLC light curves for faint stars | Not adopted: finds fewer planets |
| [0032](0032-transit-count-cadence.md) | 2026-12-15 | Transit count uses the real cadence | Live since 2026-12-16 |
| [0033](0033-review-redetrend.md) | 2026-12-15 | Masked detrending in the review step | Proposed; switch off |
| [0034](0034-release-1.md) | 2026-12-16 | Release 1: memory limit, download timeout, Gaia binary check | Live since 2026-12-16 |
| [0035](0035-queue-feeder.md) | 2026-12-16 | The star queue never runs dry: feeder with tiers | Live since 2026-12-16 |
| [0036](0036-search-order.md) | 2026-12-16 | Search the stars most likely to give a planet first | Live since 2026-12-16 |
| [0037](0037-duration-rule.md) | 2026-12-16 | Dips too long for an orbit: duration test in the review | Not passed on new stars; off |
| [0041](0041-targets.md) | 2026-12-20 | Reachable targets for v4: 10 GOLD, 5,000 stars/h, strict yield on a fixed sample | Accepted; measurement only |
| [0038](0038-duration-cut.md) | 2026-12-16 | The review rejects dips longer than 30% of the orbit | Live since 2026-12-17 |
| [0044](0044-hunt-lanes.md) | 2026-12-21 | Two hunt processes (lanes) share the GPU: 4,500 -> 5,650 stars/h, same results | Live since 2026-12-21 (release c3c14e6) |
| [0045](0045-deep-pool.md) | 2026-12-21 | Deep checks two at a time in separate processes, new leads first | Live since 2026-12-22 (release 781339f) |
| [0046](0046-newest-package.md) | 2026-12-21 | A distinct planet is graded by its newest package, not its best | Live since 2026-12-22 (release 781339f) |
| [0047](0047-same-signal.md) | 2026-12-21 | An identical re-detection reuses its signal row (no repeat review or deep check) | Live since 2026-12-22 (release 781339f) |
| [0048](0048-provisional-gold.md) | 2026-12-22 | Provisional GOLD: every check GOLD but A1, no imaging exists; shown with a caveat, never counted as GOLD | Live since 2026-12-22 (release 781339f) |
| [0049](0049-dr4-cache.md) | 2026-12-22 | Gaia DR4 answers are kept (fixed release): fewer queries, reviews and gates survive archive outages for known stars | Live since 2026-12-22 (release 781339f) |
| [0050](0050-gaia-not-critical.md) | 2026-12-22 | Gaia is not on the critical path: reviews complete when it is down, marked pending, rechecked later; pending cannot be GOLD | Live since 2026-12-22 (release 781339f) |
| [0051](0051-d3-parallel.md) | 2026-12-22 | D3 nulls split over processes: same seeds, byte-identical null tables, 3.3x faster on a heavy star | Live since 2026-12-22 (release 4236046) |
| [0052](0052-triceratops-missing-cutout.md) | 2026-12-22 | TRICERATOPS: a sector whose TESScut cutout fails is retried, then dropped with its aperture (was IndexError, lead INCOMPLETE) | Live since 2026-12-22 (release 4236046) |
| [0056](0056-gate-speed.md) | 2026-12-22 | P4 step 1: Gaia circuit breaker, DR3 answer cache, untimed gate steps side by side | Proposed |
| [0057](0057-deep-stages.md) | 2026-12-22 | P2 step 1: TRICERATOPS memory slots, stage-1 checkpoint, per-stage timings; deep workers 2 -> 3 | Proposed |
| [0059](0059-density-report.md) | 2026-12-23 | Report the b = 0 stellar-density bound, not the fitted-b ratio | Adopted (reporting) |
| [0060](0060-trust-standard.md) | 2026-12-23 | Trust standard; freeze until all tests pass | Adopted |
| [0061](0061-retire-gold-count.md) | 2026-12-23 | Retire the 10-GOLD target; dashboard tracks the trust standard | Adopted |
