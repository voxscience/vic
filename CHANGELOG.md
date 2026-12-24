# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions: [Semantic Versioning](https://semver.org/).

## [Unreleased]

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
