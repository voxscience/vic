# Vic: an independent search for transiting planets in TESS data

Vic searches public NASA TESS light curves (SPOC 2-minute and TESS-SPOC full-frame-image) for periodic transits, then vets
each signal with automated pixel-level and statistical tests. It is written and run by one independent researcher, with
software assistance from Claude (Anthropic). The author is responsible for all methods and results.

## Status, stated plainly

- **Vic has not validated or confirmed any planet.** Its outputs are *candidates that pass Vic's own screening*. None is a TOI.
- **Vic's screening has not yet been calibrated against known false positives.** A pre-registered blind test is in progress:
  60 TFOP-confirmed planets and 60 TFOP-confirmed false positives, chosen by fixed rules and frozen (SHA-256 recorded) before any
  star was run, pass through the full pipeline with their catalogue entries hidden. See [`calibration/`](calibration/). Until it
  reports, no false-positive rate is claimed for Vic's candidates.
- **Correction:** the candidate on TIC 275509464 (Zenodo 10.5281/zenodo.25472008) is withdrawn as a recommended candidate: it fails a
  secondary-eclipse false-alarm test added after publication. See [`candidates/CORRECTIONS.md`](candidates/CORRECTIONS.md).

## What the pipeline does

1. **Search:** detrending (wotan biweight, adaptive window), GPU box-least-squares over 0.5-100 d (`vic/analyze.py`, `vic/bls_gpu.py`).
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

## Measured performance (regression gate, 2026-12-23, commit 2e15cd4)

| Test | Result |
|---|---|
| Injected transits recovered as candidates, expected SNR >= 9 | 0.585 (by SNR bin: 0.12 at 9-10, 0.18 at 12-15, 0.61 at 15-20, 0.81 at 30-100) |
| False candidates in sector-scrambled copies of real light curves | 4.1 per 1,000 copies |
| False candidates in inverted copies | 0 per 100 copies |
| Known TOIs on benchmark stars found / kept as candidates | 195 / 149 of 210 |
| Known TOIs passing the second-pass review | 148 of 168 (166 reviewed while the Gaia archive was unreachable) |

Completeness below SNR 15 is low; Vic is not competitive with SPOC or QLP there.

## Known limitations

- The tier labels (GOLD/SILVER/BRONZE) are internal screening labels, not validation, and are not yet calibrated (see above).
- TRICERATOPS is run without high-resolution imaging except where ExoFOP has a public contrast curve.
- Transit model is a trapezoid fit, not a limb-darkened MCMC; impact parameter and transit-derived stellar density are not yet reported.
- Gaia DR3 is queried live; when the archive is down, neighbour and stellar-radius checks are recorded as not measured.

## Running it

Python 3.11, a CUDA GPU for the search (`cuvarbase`), and a separate Python environment for TRICERATOPS. Set `VIC_ROOT` to a data
folder. `pip install -r requirements-lock.txt`; tests: `VIC_ROOT=/tmp/vic-test pytest`.

## Licence and citation

MIT (see `LICENSE`). Cite with `CITATION.cff`. Light curves: NASA TESS mission via MAST. Gaia DR3: ESA.
