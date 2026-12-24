# 0082: aperture-size depth test (trust test C2)

Date: 2026-12-23 (UTC). Status: proposed.
recorded in verification and reported, it does not demote). Design, thresholds and pass marks fixed before any real-data result.

## Why
Trust test C2 requires an aperture-size depth test (traceability R2.B2, open). It corroborates the difference image: a transit on
the target keeps (or slightly loses, through dilution) its fractional depth as the aperture grows; a transit on a neighbour gains depth
as a larger aperture takes in more of that neighbour (LATTE, Eisner et al. 2021 sec. 3; TFOP SG1 aperture checks).

## Method (vic.verify)
Per transit (its own flanking out-of-transit mean, as the 0077 difference image): fractional depth in circular apertures of radius
1, 1.5, 2, 2.5 and 3 px around the target's WCS position. aperture_verdict compares 1 px and 2.5 px over all transits of all sectors:
- grows: mean(large - small) > 3 sigma (sigma = transit-to-transit scatter / sqrt(n)) AND > 25% of the small-aperture depth;
- flat: measured, not growing; inconclusive: < 4 transits, or the small-aperture depth below 3 sigma.
Threshold sources: 3 sigma = Vic's standard single-test level; 25% = a source at >= 1.5 px with TESS PSF sigma ~0.85 px puts well over
twice as much light into the 2.5-px aperture as into the 1-px one, so a real off-target signal exceeds 25% by a wide margin, while
pointing jitter and PSF breathing on an on-target signal change the ratio by a few percent.

## Pass marks
1. Confirmed planets (0077 draw b, 129 CP/KP; never used for this test): "grows" on <= 2% (A4 standard; one-sided upper reported).
2. Simulated NEBs, injection draw e (sample_neb_inject_0082e, sha256 97353e8c..f0cf, seed 20261235, fresh): at separations >= 2 px,
   "grows" with a Wilson lower 95% bound >= 50% (a corroborating test; the difference image remains the primary pixel test).
3. Real TFOP NEBs (draw b): reported, no mark (many are unresolved within one pixel).
Development: injection draw b (already development data).

## Amendment 1 (20:41 UTC), before any result was seen

The first runs (started 20:37) were stopped and their partial output deleted unread: a unit test with a sky-fixed neighbour at 2 px
showed the rule calling "inconclusive" because nothing reaches the 1-px aperture, which is in fact the clearest growth. Changed:
inconclusive only if neither aperture shows the transit at 3 sigma; growth threshold uses |small depth|. Injections are now fixed
on the sky (0077 amendment 8). Pass marks unchanged.

## Result (20:56 UTC): both pass marks PASS

| Mark | Result |
|---|---|
| 1. CP/KP "grows" (draw b) | 0 of 129 (one-sided upper 2.3%) -> PASS |
| 2. Simulated NEBs >= 2 px "grows" (draw e, sky-fixed) | 125 of 199, Wilson lower 55.9% >= 50% -> PASS |
| 3. Real TFOP NEBs (report) | grows 34 of 117, flat 64, inconclusive 19 |
By separation (draw e): 0.5 px 8%, 1 px 30%, 1.5 px 55%, 2 px 55%, 3 px 71%. As designed it is weaker than the difference image,
and adds little on top of it (difference image OR aperture: real NEBs 71 -> 75 of 117; planets 1 -> 1 of 129). Role: an
independent corroborating pixel test for C2, printed on the sheet; it does not demote.
