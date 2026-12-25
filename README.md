# Vic: an independent search for transiting planets in TESS data

Vic searches public NASA TESS light curves (SPOC 2-minute and TESS-SPOC full-frame-image) for periodic transits, then vets
each signal with automated pixel-level and statistical tests. It is written and run by one independent researcher, with
software assistance from Claude (Anthropic). The author is responsible for all methods and results.

## Status, stated plainly

- **Vic has not validated or confirmed any planet.** Its outputs are *candidates that pass Vic's own screening*. None is a TOI.
- **First blind calibration reported (decision 0058, release 45ba016).** 60 TFOP-confirmed planets and 60 TFOP-confirmed false
  positives, frozen (SHA-256 recorded) before any star was run, went through the full pipeline with catalogue entries hidden:
  0 of 60 false positives reached the top tier (one-sided 95% upper bound 4.9%), and 1 of 60 planets did, so the top tier is
  strict and misses most real planets. A second blind run (B2) on the current release is in progress; it is labelled partially
  unblinded because its sample was drawn after the first run's labels were seen. Results: [`docs/calibration/results/`](docs/calibration/results/).
- **Production is frozen** until Vic's trust standard (decision 0060; 16 scored tests) passes. At this export 7 of 16 pass
  (A1, A4, A5, A6, B1, B3, C3); the tests and their pass marks are in `docs/decisions/0060-trust-standard.md`.
- **Correction:** the candidate on TIC 275509464 (Zenodo 10.5281/zenodo.25472008) is withdrawn as a recommended candidate: it fails a
  secondary-eclipse false-alarm test added after publication. See [`candidates/CORRECTIONS.md`](candidates/CORRECTIONS.md).

## What the pipeline does

1. **Search:** 10-minute bins, 1-day running-median detrending, GPU box-least-squares over 0.5-100 d, repeated after masking
   each found signal (3 x its duration) (`vic/analyze.py`, `vic/bls_gpu.py`).
2. **Automatic vetting:** odd/even depth, secondary eclipse, single-event dominance, centroid shift, duration vs stellar density,
   instrument-event windows (`vic/vet.py`).
3. **Review:** trapezoid fit, sector-by-sector depth consistency, Gaia DR3 neighbours that could host the eclipse, known-object
   cross-match (`vic/review.py`).
4. **Deep checks:** TRICERATOPS false-positive probability (Giacalone et al. 2021), difference images in 2-minute and full-frame
   data with Gaia DR3 overlays, ExoFOP and NASA Exoplanet Archive look-ups (`vic/deep.py`, `vic/ffi_diff.py`, `tools/fpp.py`).
5. **Evidence standard:** every candidate is scored on 18 criteria; each is reported as pass, partial or fail with its number
   (`tools/evidence_standard.py`, decisions 0008, 0053, 0055). The criteria and their limits are in `docs/decisions/`.

Every method change has a written decision record (`docs/decisions/`) and must pass a regression gate on the exact commit
(`tools/gate.py`; reports in `docs/gate/`).

## Measured performance (regression gate, 2026-12-24, commit e92fa4f)

| Test | Result |
|---|---|
| Injected transits recovered as candidates, expected SNR >= 9 | 132 of 188 = 0.70 (by SNR bin: 0.12 at 9-10, 0.31 at 10-12, 0.53 at 12-15, 0.72 at 15-20, 0.90 at 30-100) |
| False candidates in sector-scrambled copies of real light curves | 1 of 488 copies (2.0 per 1,000) unrelated to the star; 12 more were the star's own catalogued signal surviving the scramble (decision 0095) |
| False candidates in inverted copies | 0 of 100 copies |
| Known TOIs on benchmark stars found / kept as candidates | 192 / 171 of 210 |
| Confirmed planets (TFOP CP/KP) lost to any vetting flag, 1,306 found in a population of 2,764 TOIs | 39 = 3.0% (one-sided 95% bounds 2.3% and 3.9%) |
| Strong confirmed planets (red-noise SNR >= 12, >= 3 transits) reaching CANDIDATE | 1,126 of 1,163 = 96.8% (one-sided 95% lower bound 95.8%) |

Completeness below SNR 15 is low; Vic is not competitive with SPOC or QLP there.

Every number above is recomputed from the files in `docs/calibration/data/` and `docs/calibration/results/` by
`python tools/reproduce.py` (no network or data folder needed).

## Known limitations

- The tier labels (GOLD/SILVER/BRONZE) are internal screening labels, not validation, and are not yet calibrated (see above).
- TRICERATOPS is run without high-resolution imaging except where ExoFOP has a public contrast curve.
- The limb-darkened MCMC fit (`vic/physfit.py`) is still being calibrated by simulation (trust test C1); its numbers are not used for any decision.
- Gaia DR3 is queried live; when the archive is down, neighbour and stellar-radius checks are recorded as not measured.

## Running it

Python 3.11, a CUDA GPU for the search (`cuvarbase`), and a separate Python environment for TRICERATOPS. Set `VIC_ROOT` to a data
folder. `pip install -r requirements-lock.txt`; tests: `VIC_ROOT=/tmp/vic-test pytest`.

## Licence and citation

MIT (see `LICENSE`). Cite with `CITATION.cff`. Light curves: NASA TESS mission via MAST. Gaia DR3: ESA.
