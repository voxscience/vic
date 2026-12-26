# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions: [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [4.0.0a4] - 2026-12-26
Export of gated release v5.2 (production stays frozen until the trust standard passes; 9 of 16 tests pass at this export:
A1, A2, A5, A6, B1, B3, B4, C3, D1).
### Changed
- Vetting rule: LEO-Vetter noise-floor fix (decision 0100); the LEO-Vetter false-alarm gate is applied per test, with its
  relaxations only for signals with at least 4 transits (0107, 0111); repeat-detection window as the Kepler Robovetter and LEO's
  unphysical-duration test at every SNR (0108); a star's newest search supersedes its earlier signals (0109).
- TRICERATOPS runs (`tools/fpp.py`) require the background field-star population: the query is retried, and a run without it
  is reported INCOMPLETE instead of an FPP that silently lacks the six background scenarios.
- Vetting sheets: all 8 carry 20 TRICERATOPS runs, including the withdrawn object, whose sheet states the withdrawal.
- Outgoing web requests identify as `vic-pipeline` with this repository's link.
### Known issue (fixed for the next release)
- In the vetting-sheet JSON, `ffi_diff_0016.combined.offset_sigma` treats the ratio of the all-sector offset to its
  sector-scatter error as normal. With few sectors it follows Student's t: TIC 21031853 (2 sectors, listed 7.4) is equivalent
  to 1.7 sigma, and TIC 230227930 (6 sectors, listed 3.2) to 2.3 sigma. The printed sheets give the offset with its error and
  are not affected.

## [4.0.0a3] - 2026-12-24
Second release candidate; production stays frozen until the trust standard passes (7 of 16 tests pass at this export: A1, A4, A5, A6, B1, B3, C3).
### Changed
- Vetting sheets: the header depth is the review fit's depth with its error (the box depth on the fold is shown beside it);
  stars without 2-minute pixel files get full-frame (TESScut) PRF difference images with a combined position and error ellipse
  (decision 0016 method); the C2 pixel tests (0077, 0082) are measured by the running code when a package predates them.
- Scorecard: the validated FPP level counts only from >= 20 TRICERATOPS runs, looked up per object (decision 0101).
- Report-field and record-correlation checks (`tools/correlate.py`) cover superseded duplicate packages and the public records.
### Added
- `tools/reproduce.py`: recomputes every number in this README from the files in `docs/calibration/` without network access.
- `tools/candidate_table.py`: the candidate list is written from the vetting-sheet files, so the two cannot disagree.

## [4.0.0a2] - 2026-12-24
Release candidate for the next hunt; production stays frozen until the trust standard passes (4 of 16 tests at this release).
### Changed
- CANDIDATE rule uses LEO-Vetter false-alarm tests above red-noise SNR 8 (decision 0085); difference images measured per
  transit in sky coordinates with a systematic floor (0077); vetting flags use red-noise statistics and the published
  occultation exemption (0094); a second dip at P/2 that a planet can explain is no longer binary evidence (0087b); masks after
  each found signal are 3 x its duration (0093).
- Regression gate separates scrambled copies that keep the star's own catalogued signal from true false alarms (0095).
### Added
- Result of the first blind calibration (`docs/calibration/results/RESULT_0058.md`) and the EB/FA calibrations (0062).

## [4.0.0a1] - 2026-12-23
First public release. Alpha: the screening is not yet calibrated against known false positives (see `calibration/`).
### Added
- Trust standard (decision 0060): tests and pass marks fixed in advance; production and publishing frozen until they pass.
- Pre-registered blind calibration (decision 0058) on 60 TFOP planets and 60 TFOP false positives.
- Vetting sheets for the listed candidates; operational scripts under `ops/` with tests; continuous integration.
- Secondary-eclipse false-alarm test (S5, 0053) and Gaia DR3 RUWE criterion (S6, 0055).
### Changed
- Reports print the b = 0 stellar-density bound, the quantity the check uses (0059).
- The GOLD-count target is retired (0061).
### Removed
- Candidate TIC 275509464 withdrawn (fails S5); see `candidates/CORRECTIONS.md`.
