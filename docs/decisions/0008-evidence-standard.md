# 0008 Vic Evidence Standard: when a signal may be reported outside the project

Date: 2026-12-14 (UTC). Status: accepted.
Implementation: tools/evidence_standard.py -> state/evidence/scorecards.json, scorecards.ecsv, SCORECARD.md.

## Why

The TFOP working group's
own publication policy makes the same point: preliminary results, flawed data or data open to misinterpretation
can be worse than no data. The 2026-12-14 outbox audit (decision 0007) showed that "passed the pipeline" was not
the same as "every check completed".

## Outside thresholds (what others apply)

| stage | who | bar |
|---|---|---|
| detection (TCE) | SPOC pipeline | multiple-event statistic >= 7.1 sigma, then automated and group vetting |
| TOI | TESS Science Office | vetting by at least three people; community candidates (CTOIs) submitted to ExoFOP-TESS are reviewed and become TOIs only if they meet the team standard (Guerrero et al. 2021) |
| statistically validated planet | literature (TRICERATOPS) | FPP < 0.015 and NFPP < 0.001; likely planet FPP < 0.5 and NFPP < 0.001; likely nearby false positive NFPP > 0.1 (Giacalone et al. 2021), normally with high-resolution imaging contrast curves |
| confirmed planet | literature | independent mass measurement (radial velocity or transit timing) |

## Our standard

Sixteen criteria, each with a strict (GOLD) and a minimum (SILVER) level. A criterion that was not measured is
not passed.

| id | criterion | GOLD | SILVER |
|---|---|---|---|
| D1 | detection SNR | >= 10 | >= 8.5 |
| D2 | SNR / inverted-light-curve noise floor | >= 1.5 | >= 1.3 |
| D3 | per-star false-alarm probability (>= 400 scrambled and inverted nulls) | <= 0.005 | <= 0.05 |
| C1 | transits observed | >= 4 | >= 3 |
| C2 | individual transits with positive depth | >= 90% | >= 70% |
| C3 | largest single-transit share of the signal | <= 35% | <= 50% |
| C4 | SNR in each half of the data | >= 5 | >= 3 |
| C5 | depth consistent across sectors (p) | >= 0.01 | >= 1e-6 |
| S1 | odd/even depth difference | < 3 sigma | < 3 sigma |
| S2 | secondary eclipse | < 3 sigma | < 3 sigma |
| S3 | SAP / PDC SNR ratio | >= 0.7 | >= 0.5 |
| S4 | planet radius | <= 8 Re | <= 22 Re |
| A1 | TRICERATOPS | validated level | likely-planet level |
| A2 | difference image | measured, offset < 3 sigma | offset < 3 sigma if measured |
| K1 | no prior ExoFOP report; no confirmed planet at this period (NASA Exoplanet Archive) | required | required |
| K2 | not in the TESS eclipsing binary catalogue (Prsa et al. 2022) | checked and absent | absent if checked |

Tiers: GOLD = every criterion at GOLD. SILVER = every criterion at least SILVER. BRONZE = anything else.

Rules of use
SILVER is monitored and completed; BRONZE stays internal.
- Wording outside the project: "planet candidate". Never "validated" or "confirmed": GOLD meets the statistical
  validation level of TRICERATOPS but lacks high-resolution imaging and a mass measurement.
- A second signal on a star that already hosts a planet or candidate strengthens both (multi-planet systems
  have far fewer false positives; Lissauer et al. 2012) but does not lower any threshold.
- Thresholds change only through a new decision entry.

## First scoring (2026-12-14 ~22:00 UTC)

All 47 outbox packages scored BRONZE: no signal yet had a per-star false-alarm test of its own (D3), and the
eclipsing-binary catalogue (K2) could not be reached from the local machine (VizieR timed out). Six packages fail S2
(secondary eclipse 3.2-3.8 sigma): TIC 76228620, 154437244, 177236262, 21125612, 235685318, 96025853.
False-alarm tests for the 21 signals with no failing criterion were started (tools/fap_batch.py).
