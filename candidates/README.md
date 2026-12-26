# Candidates

Periodic transit signals that pass Vic's automated screening. **None is validated, confirmed or a TOI.** In the first blind
calibration (decision 0058), 0 of 60 TFOP-confirmed false positives reached the top tier (one-sided 95% upper bound 4.9%) and 1 of
60 confirmed planets did. The screening is strict, and its false-positive rate is bounded, not zero
(see [`../docs/calibration/results/`](../docs/calibration/results/)). Treat every entry as a candidate that needs independent vetting.

| Object | Period (d) | Depth (ppm) | Rp (R⊕) | Tmag | Gaia RUWE | Secondary FAP (S5) | Density bound (b=0) | Secondary 3σ limit (ppm) | Status | Vetting sheet | Zenodo |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TIC 150029903 | 21.16016 | 1135 ± 87 | 6.83 | 12.46 | 1.08 | 0.305 | 1.44 | 205 | passes all 18 Vic screening criteria; not validated | [sheet](vetting_sheets/TIC150029903_VETTING_SHEET.pdf) | - |
| TIC 21031853 | 11.72743 | 362 ± 27 | 3.44 | 11.25 | 0.83 | 0.17 | 0.84 | 76 | passes all 18 Vic screening criteria; not validated | [sheet](vetting_sheets/TIC21031853_VETTING_SHEET.pdf) | - |
| TIC 230227930 | 4.49879 | 298 ± 29 | 3.35 | 10.92 | 0.78 | 0.373 | 0.80 | 124 | passes all 18 Vic screening criteria; not validated | [sheet](vetting_sheets/TIC230227930_VETTING_SHEET.pdf) | - |
| TIC 233171940 | 14.15555 | 520 ± 59 | 4.62 | 11.71 | 1.12 | 0.107 | 0.76 | 107 | passes all 18 Vic screening criteria; not validated | [sheet](vetting_sheets/TIC233171940_VETTING_SHEET.pdf) | - |
| TIC 275509464 | 7.01086 | 488 ± 24 | 3.89 | 10.56 | 0.83 | 0.028 | 1.72 | 110 | withdrawn: fails S5 secondary-eclipse test | [sheet](vetting_sheets/TIC275509464_VETTING_SHEET.pdf) | 10.5281/zenodo.25472008 (correction in preparation) |
| TIC 29778632 | 25.62945 | 765 ± 36 | 4.12 | 11.69 | 0.82 | 0.315 | 0.81 | 107 | passes all 18 Vic screening criteria; not validated | [sheet](vetting_sheets/TIC29778632_VETTING_SHEET.pdf) | - |
| TIC 306990399 | 13.37529 | 1427 ± 99 | 3.16 | 12.06 | 0.90 | 0.286 | 1.48 | 384 | passes all 18 Vic screening criteria; not validated | [sheet](vetting_sheets/TIC306990399_VETTING_SHEET.pdf) | 10.5281/zenodo.25471505 (v1 files restricted; open version in preparation) |
| TIC 353855214 | 23.17198 | 675 ± 31 | 3.33 | 11.39 | 1.01 | 0.294 | 0.98 | 92 | passes all 18 Vic screening criteria; not validated | [sheet](vetting_sheets/TIC353855214_VETTING_SHEET.pdf) | - |

**Columns.** Secondary FAP: false-alarm probability of the deepest dip between phases 0.25 and 0.75, against 1,000 wrong-period
folds of the same light curve (top tier needs at least 0.05). Density bound: the maximum transit-implied stellar density (impact
parameter 0) divided by the catalogue density; near or above 1 means the duration fits the star; Vic flags values below 1/6.

**Each vetting sheet** shows the binned transit, odd and even transits, phases 0.25-0.75 with the primary masked, a TESScut
difference image with Gaia DR3 sources, the host star (Tmag, Teff, R*, log g, RUWE, contamination), and a table of Gaia neighbours
within 2.5 arcmin with the eclipse depth each would need to mimic the signal (full table in `*_vetting_sheet.json`).

Corrections: [CORRECTIONS.md](CORRECTIONS.md).
