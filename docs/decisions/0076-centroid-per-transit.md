# 0076: search-stage centroid flag uses per-transit shifts with an empirical error

Date: 2026-12-23 (UTC). Status: proposed.
Pass marks fixed before the paired runs below.

## Problem

The centroid flag (vet.py, from v1, threshold 5 sigma, no source) compares the median centroid in transit with the median in the
neighbourhood (1-3 transit durations away) over all transits, with a white-noise error from the MAD. TESS centroids carry
pointing jitter, momentum-dump steps and scattered-light trends, so that error is too small. Measured: the flag fired on 9-11 of
150 flux-only injected transits (0070 long-duration run), which change no centroid at all. Recomputed on the 11 flagged stars:
old statistic 2.7-10.1 sigma (9 of 11 above 5), new statistic 0.7-1.8; on 12 unflagged injected stars, old 0.1-8.3, new 0.2-2.0.
Same failure mode as odd/even and secondary (L16): white-noise errors on red-noise data.

## Change

One shift per transit (in-transit median minus that transit's own neighbourhood, >= 3 and >= 6 points), statistic = mean shift /
standard error of the per-transit shifts (>= 3 transits), maximum over the two axes; threshold unchanged (5). Kepler DV and the
Robovetter likewise derive centroid significance from per-event or per-quarter scatter rather than from point errors
(Bryson et al. 2013 sec. 3; Twicken et al. 2018 sec. 4) - details to be checked against the round-3 research note.

## Pass marks

1. 0066 development draw, paired (tools/flag_bench.py paired_all ... centroid_per_transit): confirmed planets with the centroid flag
   not more (one-sided exact McNemar p >= 0.05 for an increase); TFOP FPs caught by it reported (now 7 of 228).
2. Flux-only injections: the 0070 long-duration copies flagged by centroid with the switch on, judged by decision 0069 against 2%.
3. Validation on the 0067 draw before adoption; trial gate.
Known limit: with 3-4 transits the per-transit scatter is itself uncertain, so the test loses power on few-transit signals; the
deep-stage difference image remains the pixel-level test.

## Result of pass marks 1-2 (development), 2026-12-23 ~19:25 UTC: PASS

1. 0066 draw: confirmed planets with the centroid flag 3 -> 5 of 296 (5 new, 3 cleared; one-sided p = 0.36; upper 95% 3.5%) -> PASS;
   TFOP FPs caught 7 -> 31 of 228 (28 new, 4 cleared).
2. Long-duration flux-only injections: centroid flag 9 -> 0 of 150 (upper 95% 2.0%) -> PASS by decision 0069 against 2%.
Next: validation on the 0067 draw (pass mark 3), then a trial gate.

## Result of pass mark 3 (validation, 0067 draw), 2026-12-23 ~20:04 UTC: PASS

Confirmed planets with the centroid flag 4 -> 7 of 296 (5 new, 2 cleared; one-sided p = 0.23; 95% upper 4.4%); TFOP FPs caught
11 -> 45 of 233 (41 new, 7 cleared). Pass mark met; trial gate next. Caveat against trust test A4 (2% limit, judged by decision
0069 bounds): 7/296 = 2.4% here, 5/296 in development, 12/592 = 2.0% combined -> UNRESOLVED, as the old flag (4/296) was.
All 7 flagged planets are deep hot Jupiters (depth 1.2-11%: HATS-11 b, XO-2 N b, TOI-519 b, HATS-77 b, CoRoT-1 b, WASP-19 b,
WASP-64 b). A deep transit on the target moves the photocentre whenever other stars contribute light to the aperture, so the shift
is real but does not mean the source is elsewhere. Next iteration (new decision, fresh validation draw): judge the implied source
offset (centroid shift divided by the fractional depth, Bryson et al. 2013 sec. 2) instead of the shift's significance.

## Superseded in use by 0080 (20:20 UTC)

On the 0080 validation draw this flag alone flagged 9 of 186 confirmed planets (4.8%). It is adopted only with 0080 (source offset),
which brings that to 0 of 186. Its 0076-only trial gate was stopped unfinished; the combined gate replaces it.
