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
| [0058](0058-blind-calibration.md) | 2026-12-23 | Blind calibration on 60 TFOP planets and 60 TFOP false positives (pre-registered; record filed late) | Adopted |
| [0059](0059-density-report.md) | 2026-12-23 | Report the b = 0 stellar-density bound, not the fitted-b ratio | Adopted (reporting) |
| [0060](0060-trust-standard.md) | 2026-12-23 | Trust standard; freeze until all tests pass | Adopted |
| [0061](0061-retire-gold-count.md) | 2026-12-23 | Retire the 10-GOLD target; dashboard tracks the trust standard | Adopted |
| [0062](0062-calibration-suite.md) | 2026-12-23 | Calibration suite: EB, FA, PAR, TRI (pre-registered) | Adopted |
| [0063](0063-flow-calibration.md) | 2026-12-23 | Flow calibration: injected planets, simulated binaries and noise copies followed through search and review | Adopted |
| [0064](0064-harmonic-prewhitening.md) | 2026-12-23 | Remove coherent stellar variability before detrending (Kepler TPS step; comb guard) | Proposed (switch OFF) |
| [0065](0065-repeat-phase-check.md) | 2026-12-23 | Same-phase repeat after masking is a residual, not a demotion (A2) | Withdrawn (rule was right; reason now records the phase) |
| [0066](0066-flag-accuracy-benchmark.md) | 2026-12-23 | Flag accuracy measured on 300 TFOP-confirmed planets + 300 TFOP FPs (A4) | Accepted (measurement); run in progress |
| [0067](0067-flag-replacement.md) | 2026-12-23 | Replace odd/even, secondary, variable-star flags with red-noise- and trial-corrected LEO-Vetter tests (A4) | ADOPTED for variable-star (validation + trial gate passed 2026-12-24) |
| [0068](0068-uniqueness-replaces-sde.md) | 2026-12-23 | Model-shift uniqueness test replaces SDE in the CANDIDATE rule (I2) | Trial FAILED (scrambled 20.5 vs 4.1 per 1,000); redesign with full LEO FA suite |
| [0069](0069-pass-marks-as-bounds.md) | 2026-12-23 | Trust-standard pass marks judged by 95% bounds (PASS / FAIL / UNRESOLVED); B2 restated as bounded rate <= 5% | Adopted |
| [0070](0070-biweight-detrending-for-vetting.md) | 2026-12-23 | Adaptive biweight detrending (0006 switch) re-trialled for vetting accuracy and red noise | Proposed; development run started |
| [0071](0071-false-alarm-suite-replaces-sde.md) | 2026-12-23 | LEO-Vetter false-alarm tests replace SDE >= 8 in the CANDIDATE rule | ADOPTED (independent D2 passed) |
| [0075](0075-deep-stage-dispositions.md) | 2026-12-23 | Deep-stage dispositions follow the TRICERATOPS zones (Giacalone 2021) | Proposed; judged on B2 |
| [0076](0076-centroid-per-transit.md) | 2026-12-23 | Search-stage centroid flag: per-transit shifts, empirical error | ADOPTED together with 0080 |
| [0077](0077-difference-image-offset-rule.md) | 2026-12-23 | Difference image per transit (defect fix) and offset rule with systematic floor | Adopted (v5 gate) |
| [0078](0078-biweight-search-only.md) | 2026-12-23 | Biweight for the search only; flags and FA tests on the production light curve | Proposed; measurement queued |
| [0079](0079-physical-fit-calibration.md) | 2026-12-23 | Physical transit fit (C1) calibrated by simulation (interval coverage) | Pass marks fixed; run started |
| [0080](0080-centroid-source-offset.md) | 2026-12-23 | Centroid flag on the implied source offset (shift x (1-depth)/depth) | ADOPTED (validation + trial gate passed) |
| [0081](0081-flag-errors-red-noise.md) | 2026-12-23 | Odd/even and secondary: red-noise errors, look-elsewhere-corrected secondary | Validation passed (adopt); trial gate queued |
| [0082](0082-aperture-size-depth-test.md) | 2026-12-23 | Aperture-size depth test (C2), measurement only | Both marks passed; adopted as reporting test |
| [0083](0083-calibration-engine.md) | 2026-12-23 | Calibration engine: full labelled population, sealed holdout, cross-validated loops | Protocol adopted; stage 1 running |
| [0084](0084-c3-checks-calibrated.md) | 2026-12-23 | C3 checks calibrated on confirmed planets (floor, native timing, error scale) | Proposed |
| [0085](0085-candidate-limit-snr8-leo.md) | 2026-12-23 | CANDIDATE limit at SNR 8 with LEO false-alarm suite (chases dropped) | Adopted (v5 gate) |
| [0086](0086-flag-accuracy-injections.md) | 2026-12-23 | Flag accuracy on injected planets; too-few-transits as a TWO_TRANSIT class | Proposed; injection run started |
| [0087](0087-repeat-occultation.md) | 2026-12-24 | Repeat-of-earlier-signal: residuals never demote; second dips only if occultation albedo > 1 | Proposed; population re-run started |
| [0087b](0087b-repeat-rule-second-dip.md) | 2026-12-24 | Repeat rule: second dips at P/2 (two per orbit) or with planetary albedo (2-sigma) are not binary evidence; residuals not exempted | Adopted (v5 gate; population mark pending) |
| [0088](0088-flag-accuracy-host-injections.md) | 2026-12-24 | Flag accuracy on injections into confirmed-planet hosts (validity control: v1 flags must fail) | Proposed; run on second machine |
| [0089](0089-c1-convergence-rule.md) | 2026-12-24 | C1 fit convergence: split-Rhat <= 1.01 and ESS >= 400 replace the 1% tau-stability clause | Proposed; SBC re-run |
| [0090](0090-trust-standard-scope.md) | 2026-12-24 | B5 and C6 taken out of the scored trust standard (17 -> 15) | Adopted |
| [0091](0091-a4-total-flag-loss.md) | 2026-12-24 | A4 judged on total planet loss across all flags (upper bound <= 5%, target 2%); revisit | Adopted |
| [0092](0092-d1-injection-completeness.md) | 2026-12-24 | Trust test D1: injection completeness of the hunt (SNR >= 12, >= 5 transits: lower bound >= 90%) | Adopted |
| [0093](0093-mask-width.md) | 2026-12-24 | Iterative-search mask width (A2 mask residuals): f = 1.5 vs 2.0 vs 3.0 | Adopted (v5 gate; D1 mark pending) |
| [0094](0094-v5-flag-set.md) | 2026-12-24 | v5 vetting flag set: red-noise odd/even and secondary with DR25 occultation exemption, retuned transit-count flags | Adopted (v5 gate; A4 grade pending) |
| [0095](0095-gate-known-signal-leaks.md) | 2026-12-24 | Gate: null-copy CANDIDATEs at the host's own catalogued period are leaks, excluded both sides | Adopted (v5 gate) |
| [0096](0096-scorecard-one-card-per-object.md) | 2026-12-24 | Scorecard: one card per object; searches that disagree take the lowest tier | Adopted (code) |
| [0097](0097-search-redetrend.md) | 2026-12-24 | Re-fit the trend after each found signal is masked (A2 root cause: median bias) | Development |
| [0098](0098-c1-independent-ensembles.md) | 2026-12-24 | C1: 4 independent ensembles, rank-normalised R-hat and bulk/tail ESS (replaces 0089 statistic) | Proposed; fresh draw running |
| [0099](0099-a3-scope.md) | 2026-12-24 | A3 scope: >= 3 transits; defect test with listed causes; A3b rate >= 95% (lower bound >= 90%) | Adopted |
| [0100](0100-leo-noise-and-fit-fallback.md) | 2026-12-24 | LEO-Vetter on noise-homogeneous sectors; fixed-b fallback when its transit fit does not converge | Development |
| [0101](0101-c4-twenty-runs.md) | 2026-12-24 | C4: the validated FPP level counts only from >= 20 TRICERATOPS runs (object rule) | ADOPTED (next gate) |
| [0102](0102-a4-includes-leo-gate.md) | 2026-12-24 | A4 total includes the LEO gate; A3 defect only behind an unmeasured check | PROPOSED |
| [0103](0103-c1-convergence-without-50-tau.md) | 2026-12-24 | C1: convergence by R-hat and ESS alone, 100k-step cap; fresh draw pre-registered | PROPOSED |
| [0097b](0097b-redetrend-after-transits-only.md) | 2026-12-24 | Re-fit the trend only after masking a transit-like signal; a repeat with < 3 transits demotes nothing (0097 fails mark 1) | NOT ADOPTED |
| [0104](0104-search-slots.md) | 2026-12-24 | Ten signal places per star (Kepler DR25); a repeat of an earlier period uses none (D1) | PROPOSED |
| [0105](0105-d1-like-for-like.md) | 2026-12-24 | D1 like-for-like: detection (expected red SNR) and vetting (measured red SNR) separately | ADOPTED |
| [0106](0106-size-flag-source.md) | Source of the 22 R_E size limit; raising it evaluated, not proposed | RECORD |
| [0107](0107-leo-gate-per-test.md) | LEO noise tests gate only at SNR_red <= 14; invalid_transits, dmm dropped | PROPOSED |
| [0108](0108-residual-window-and-duration-test.md) | Residual window from the earlier signal (Robovetter); physical-duration test at every SNR | PROPOSED |
| [0109](0109-newest-search-supersedes.md) | 2026-12-24 | A star's newest search supersedes its earlier signals and reviews (no double counting after a re-search) | PROPOSED |
| [0110](0110-c1-priors-match-simulations.md) | 2026-12-24 | C1 fit priors are physical ranges and the simulations draw truths from exactly those priors (SBC premise) | PROPOSED |
| [0111](0111-leo-gate-few-transit.md) | 2026-12-25 | The 0107 LEO-gate relaxations apply only to signals with >= 4 transits (v5.2 gate escapes were 2-3 transit coincidences) | PROPOSED |
| [0112](0112-b2-redesign.md) | 2026-12-25 | B2 redesign: capability estimand, worst-case verdict rule, B2b >= 124 FPs on a temporal holdout, vetting-only certification, run 1 UNRESOLVED | ADOPTED |
| [0005](0005-phase1-batch-glitch-map-peaks-formats.md) | 2026-12-14 | Phase 1 batch: glitch map, below-threshold peaks, standard package formats, dev worktree | Accepted (index row added 2026-12-23 by tools/doc_check.py) |
| [0006](0006-adaptive-biweight-detrending.md) | 2026-12-14 | Adaptive biweight detrending (switch off; recovery neutral) | Built, OFF; re-trialled as 0070 (index row added 2026-12-23 by tools/doc_check.py) |
| [0007](0007-incomplete-checks-never-pass.md) | 2026-12-14 | A check that did not run never counts as passed; TRICERATOPS apertures for FFI-only stars | Accepted (index row added 2026-12-23 by tools/doc_check.py) |
| [0008](0008-evidence-standard.md) | 2026-12-14 | Evidence standard: when a signal may be reported outside the project | Accepted (index row added 2026-12-23 by tools/doc_check.py) |
| [0009](0009-triceratops-limb-darkening-patch.md) | 2026-12-14 | Local patch to TRICERATOPS 1.1.0: nearest-grid-point limb darkening | Accepted (index row added 2026-12-23 by tools/doc_check.py) |
| [0010](0010-wcs-difference-image-and-stellar-radius.md) | 2026-12-14 | Difference image located by WCS; stellar radius from Gaia DR3; no silent defaults | Accepted (index row added 2026-12-23 by tools/doc_check.py) |
| [0018](0018-0024-phase3-search-switches.md) | 2026-12-15 | 0018-0024 Phase 3: seven search switches | Proposed; one trial gate per switch (index row added 2026-12-23 by tools/doc_check.py) |
| [0025](0025-0027-extra-scores.md) | 2026-12-15 | 0025-0027 Phase 4: extra scores, shadow only | Proposed (index row added 2026-12-23 by tools/doc_check.py) |
| [0042](0042-a2-from-full-frame.md) | 2026-12-21 | A2 from the full-frame difference image when the 2-minute one cannot decide | Proposed (index row added 2026-12-23 by tools/doc_check.py) |
| [0043](0043-rule-c-v4.md) | 2026-12-21 | Rule C for v4: stop the search where rule C itself stops | Proposed (index row added 2026-12-23 by tools/doc_check.py) |
