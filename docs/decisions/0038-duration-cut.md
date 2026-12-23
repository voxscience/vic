# 0038 The review rejects dips longer than 30% of the orbit

Date: 2026-12-16 (UTC). Status: accepted.

## Change

Switch `[phase3] duration_cut`. The second-pass review rejects a signal when the duration found by the search is over 30% of the period.
The search, the CANDIDATE rule and the tiers do not change. The a/R* part of the rule of 0037 is not included: it caused every loss there.

## Evidence (all from 0037; no new measurement)

| Sample | Lost with the 30% cut |
|---|---|
| Known planets and TOIs on stars that did not choose the rule | 0 of 272 |
| Injected planets of 1 d and more, new | 0 of 259 |
| Injected planets of 0.5-1 d, a/R* of 2 and more, new | 0 of 184 |
| GOLD and SILVER | 0 of 25 |
| Stored leads that passed the review | 34 of 299 rejected; 88% of them also fail another LEO false-alarm test |

Limits of this evidence: the cut was proposed on its own after the combined rule had failed on these same new stars. In the first samples it lost
2.4% of injected planets of 0.5-1 d (544, large stars oversampled). There is no independent proof that a rejected lead is not a planet.

## Conditions (written before the gate)

1. The plain gate passes with the switch on, with known TOIs, review passes and GOLD/SILVER membership as in the gate of the live release (20261216T1746Z-e6ba54134226).
2. 30 minutes of watching after the switch; back to e6ba541 if a check fails.

Reviews already stored are not changed by this release.

## Result

Gate 20261216T2342Z-15fd9405994f passed; every scientific number and every tier member equal to the gate of the live release (145 of 168 review passes, 124 known TOIs kept, escapes 2 and 2).
Live 2026-12-17 00:45 UTC; backup `vic-v3-20261217T004346Z.db`; 30-minute watch passed at 01:18 UTC, no restarts. The release restart interrupted one deep run; it was started again at 00:48 UTC and works.
First 18 reviews: the cut applied to 3 signals (dips of 40%, 45% and 51% of the orbit), each also rejected by another test. No signal over 30% passed.
