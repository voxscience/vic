# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions: [Semantic Versioning](https://semver.org/).

## [Unreleased]
### Changed
- `tools/predict.py`, `tools/system_facts.py`: observing site set by `VIC_SITE="lat,lon,height_m,label"` (default Kitt Peak).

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
