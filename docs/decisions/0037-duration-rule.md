# 0037 Dips too long for an orbit: LEO's duration test in the review

Date: 2026-12-16 (UTC). Status: combined rule not passed.

## Why

The review compares the dip with the longest one the star allows. For a large star with a period under a day that limit is near half the orbit, so pulsating stars pass. 41 of 311 leads that passed the review have a dip longer than 30% of the period.

## Rules compared

- LEO: fail if the fitted duration is over 0.5 of the period, the expected duration is under 0.6 of the fitted one, or the fitted a/R* is under 1.5. LEO as published also fails a star with a/R* under 2.
- 30%: fail if the duration found by the search is over 30% of the period.
- Combined: fitted a/R* under 1.5, or over 30%.

Share rejected (`tools/duration_rule.py`, `duration_measure.py`, `duration_inject.py`):

| Sample | LEO | LEO as published | 30% | Combined |
|---|---|---|---|---|
| Injected planets found as CANDIDATE (4,665, none under 1 d) | 26 (0.6%) | 27 | 0 | 1 |
| Benchmark TOIs (209 of 210 measured) | 6 (2.9%) | 6 | 0 | 0 |
| Injected planets 0.5-1 d, a/R* over 2 (388) | 2.8% | 2.8% | 0 | 2.8% |
| Injected planets 0.5-1 d, all (544, large stars oversampled) | 20% | 31% | 2.4% | 20% |
| Scrambled candidates, live rules (7, 3 of them inverted) | 5 | 5 | 0 | 3 |
| Scrambled candidates, trial rules (32) | 9 | 20 | 18 | 19 |
| Leads that passed the review (299 of 311 measured) | 70 | 83 | 34 | 54 |
| of these with periods under 1 d (67) | 39 | 51 | 32 | 45 |

## Reading

- The expected-duration part causes all 6 TOI losses and 25 of the 26 losses among injected planets. It depends on the catalogue radius, and 3 of the 6 TOIs have the default radius of 1.0.
- The a/R* part loses planets only close to large stars: 93% at a true a/R* of 1.0-1.5, 43% at 1.5-2, 10% at 2-3, none above 3.
- Of the leads the 30% cut rejects, 88% also fail another LEO false-alarm test (27% of all leads do). For LEO's own test it is 43%.

## Proposal

The combined rule. It was put together after seeing these samples, so the numbers flatter it. Before going live: a test on new stars, then the gate.

Limits: the injected planets under 1 d were measured at their true period and time, without the search. 12 leads could not be fitted. There is no independent proof that a rejected lead is not a planet.

## Result on new stars (2026-12-16 21:13 UTC): not passed, the rule stays off

| # | Limit | Combined rule | 30% cut alone |
|---|---|---|---|
| 1 | at most 2 of 272 known planets and TOIs lost | **7: missed** | 0 |
| 2 | at most 5% of those under 1 d | **5 of 24 (21%): missed** | 0 |
| 3 | at most 1% of new injected planets, 1 d and more | 0 of 259 | 0 |
| 4 | at most 5% of new injected planets, 0.5-1 d, a/R* of 2 and more | 3 of 184 (1.6%) | 0 |
| 5 | GOLD kept, SILVER losses explained | 0 of 25 lost | 0 |

Every loss in samples 1 and 2 comes from the a/R* part. Five of the 7 are community candidates (CTOIs), not confirmed planets, so some may be false. The limits were set before the test and are not changed after it.
The production gate was stopped: it could no longer lead to a release. The live code is unchanged.

The 30% cut alone meets all five limits on these stars. It rejects 34 of the 299 stored leads, the combined rule 54.
