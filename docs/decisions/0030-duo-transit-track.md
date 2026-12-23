# 0030 Two-transit track

Date: 2026-12-15 (UTC). Status: proposed, switch `duotransit` off.

Two dips of the same depth and length, and no third one, become a signal of kind `duo` with verdict DUO. It lists every period that the
gaps in the data allow. It has its own completeness and false-alarm numbers and never enters the CANDIDATE list. The track uses a 3 d
running median, because the 1 d one flattens transits of 6 h and more. Measured with `tools/duo_track.py`.

## Results (2026-12-15, 200 stars, `transit_safe_filter` on)

Injected planets with exactly two transits in the data, 2-11 Earth radii, periods of 20 d and more:

| Depth (ppm) | Found |
|---|---|
| below 500 | 0 of 40 |
| 500-1,000 | 5 of 35 |
| 1,000-2,000 | 7 of 31 |
| 2,000-4,000 | 12 of 34 |
| above 4,000 | 30 of 60 |
| all | 54 of 200 |

The true period is in the list for 53 of the 54. False alarms: 0 on the inverted copies, 0 on the scrambled copies, 0 on the real data.
With 200 inverted copies this means below 1.5% per star (95%). Two earlier versions were tuned on the first 12 of these stars.

Deep dips that are still missed have not been looked at one by one.
