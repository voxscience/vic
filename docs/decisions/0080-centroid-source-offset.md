# 0080: search-stage centroid flag judged on the implied source offset

Date: 2026-12-23 (UTC). Status: proposed.
with `centroid_per_transit`, decision 0076). Pass marks fixed before any run.

## Why

0076 validation: all 7 confirmed planets flagged by the per-transit centroid test are deep hot Jupiters (depth 1.2-11%). A transit
on the target moves the photocentre by about depth x (target position - out-of-transit photocentre) whenever other stars add light
to the aperture, so a deep on-target transit gives a highly significant but small shift. The source position is what matters:
offset from the out-of-transit photocentre = shift x (1 - depth) / depth (Bryson et al. 2013, sec. 2).

## Change

Flag only if the shift is > 5 sigma (as 0076) AND the implied source offset is >= 0.5 px (10.5") AND > 3 sigma (thresholds as the
difference-image rule 0077, Thompson et al. 2018 app. A.5.1 analogue for TESS pixels).

## Pass marks

1. Development, 0066 draw (paired; both arms with centroid_per_transit on): CP/KP flagged not more (one-sided McNemar p >= 0.05);
   TFOP FP catch reported.
2. Validation on a fresh draw (TFOP CP/KP and FP not in any earlier sample or B2): CP/KP with the centroid flag, one-sided 95%
   upper bound <= 2% (trust test A4 by decision 0069) or, if the draw is too small for that, not more than 0076 (p >= 0.05).
3. Trial gate.

## Result of pass mark 1 (development, 0066 draw), 20:16 UTC: PASS

Both arms with centroid_per_transit: CP/KP flagged 5 -> 0 of 296 (5 cleared, 0 new); TFOP FPs caught 31 -> 12 of 228 (old v1 flag: 7).
The catch given up is the shift-only part; pixel-level localisation stays with the difference image (0077).
Validation draw (pass mark 2): ops/calibration/sample_flagval_0080.preregistered.json, sha256 faeaad65..f586: all 188 remaining
CP/KP and 200 of 378 FPs, seed 20270103 (0 of 188 gives a one-sided 95% upper bound of 1.6%).

## Result of pass mark 2 (validation, 0080 draw), 20:20 UTC: PASS

Measured 186 CP/KP and 156 FPs (46 without 2-minute data). Centroid flag on CP/KP: 0076 alone 9 of 186 (4.8%), with 0080 **0 of 186**
(one-sided 95% upper 1.6% <= 2%, so the centroid flag passes trust test A4 by decision 0069). FPs caught: 22 -> 4 of 156.
0076 is adopted only together with 0080 (0076 alone would fail A4: 9/186 here). The 0076-only trial gate was stopped and replaced
by one trial gate with both switches (pass mark 3), started 20:20 UTC.

## Trial gate (21:01 UTC, commit 5d192b8, switches centroid_per_transit + centroid_source_offset): PASSED (33 min)
known kept 149 -> 152; completeness SNR >= 9 0.585 -> 0.601; scrambled 4.10 = 4.10 per 1,000; inverted 0; unit tests 246 passed.
Caveat (L30): this gate ran from the working tree before gates used a frozen worktree; the edits made during it were switch-guarded
(off). Adopted: both switches enter W7.
