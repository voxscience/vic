# 0010 Difference image located by WCS; stellar radius from Gaia DR3; no silent defaults

Date: 2026-12-14 (UTC). Status: accepted, pending gate.

## Found while writing up TIC 29778632 (first GOLD under decision 0008)

1. verify.diff_image took the brightest pixel of the target pixel file as the target. On TIC 29778632 a brighter
   star sits in the corner of the 11x11 stamp, so the centroid offset (0.36 sigma) and the plot marker referred to
   that neighbour. Criterion A2 had therefore not been measured for this star, and the GOLD rating was withdrawn.
2. review used a 1 Rsun default when the TIC row had no radius, and reported the planet radius as if measured.
   TIC 29778632 is 1.37 Rsun (Gaia DR3 FLAME; ExoFOP agrees), so both planet radii were 27% too small
   (3.0 -> 4.1 and 2.3 -> 3.2 Earth radii).

## Changes

- verify.diff_image: target pixel from the target's sky position (RA_OBJ/DEC_OBJ) through the WCS of the aperture
  extension; centroid and peak test around that pixel; records target_from ("wcs" or "brightest_pixel"), target
  and brightest-pixel positions; the plot marks both. Evidence standard A2 counts for GOLD only with target_from
  = wcs, offset < 3 sigma and the difference peak on the target in every usable sector.
- review.gaia_star_params: radius, Teff and mass from Gaia DR3 astrophysical parameters (FLAME, else GSP-Phot) when
  the TIC has no radius; rstar_source recorded in fit.json and the report. If neither exists the source is
  "assumed 1 Rsun", and evidence standard S4 counts as not measured for GOLD. A float-precision bug that garbled
  19-digit Gaia source IDs when reading a table row was found and fixed in the same function.

## Result on TIC 29778632 (dev dry run, before gate)

Sector 95 difference image: target from WCS at pixel (3.89, 4.95); difference peak on target (1/1 sector);
offset 12.4 +/- 7.0 arcsec (1.76 sigma); difference-image SNR 3.0 (one sector, at the usable limit: supportive,
not strong). Gaia: source 4668621621028782976, G 12.11, radius 1.366 Rsun, Teff 5652 K, mass 0.96 Msun,
parallax 2.489 mas, RUWE 0.82 (no sign of an unresolved companion); the only other source within 30 arcsec is
G 20.2 at 17.5 arcsec, too faint to produce the dip.

## Multiplicity

The 16.8-day signal on the same star is SILVER: D2 (SNR / noise floor 1.45 against 1.5) and A2 (no usable
difference image for a shallower signal with one 2-minute sector). Thresholds are not lowered for one star after
seeing its data. Multi-transiting systems have far lower false-positive rates (Lissauer et al. 2012), but that is
a prior on the system, not a measurement of the weaker signal.

Companion rule, ADOPTED: a SILVER signal may be included,
clearly labelled as a lower-confidence companion, in the report of a GOLD signal on the same star, only if the
pair passes three pre-declared two-planet tests (tools/multiplicity.py), applied identically to every star:
- T1 not an alias: period ratio more than 5 sigma from every n/m with n, m <= 6, and transit coincidences no
  more than about twice chance.
- T2 same star: the inner transit duration matches the outer one scaled by (P_in/P_out)^(1/3) within 3 sigma.
- T3 room for both: at least 8 mutual Hill radii apart (masses from the Chen & Kipping 2017 radius-mass relation;
  Hill stability for two planets needs 2 sqrt(3) = 3.5, Gladman 1993).
The companion keeps its own SILVER label and is never reported on its own. The scorecard records the tests
(companion_tests, report_with_gold).

TIC 29778632, 16.8 d with 25.6 d: T1 ratio 1.52165, 1583 sigma from 3:2, 4 coincidences against 3.4 by chance;
T2 6.46 +/- 0.46 h measured against 6.31 h predicted (0.3 sigma); T3 9.3 mutual Hill radii with the corrected
radii (4.1 and 3.2 Earth radii, about 16 and 10 Earth masses). All pass. An error in the first T3 calculation
(wrong constant in the inverted Chen & Kipping relation, doubling the masses and giving 7.5) was found and fixed
before the rule was applied.
