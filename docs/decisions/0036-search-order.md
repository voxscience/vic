# 0036 Search the stars most likely to give a new planet first

Date: 2026-12-16 (UTC). Status: accepted.

## Finding: the old priority did not predict our finds

Yardstick: 366,242 searched stars up to 2 solar radii, 60 of them with a lead (passed the review, image on target, not demoted, period at least 1 d; `tools/ranking_fit.py`).

| Order | Leads in the best 10% of stars | 20% | 30% |
|---|---|---|---|
| Old priority | 13% | 17% (95%: 8-25) | 20% |
| **New score** | 42% | 63% (50-75) | 73% |
| Number of sectors only | 40% | 68% (55-78) | 75% |

The old model assumed a noise level and a smooth detection curve, and took 90% off for planets the SPOC search "must have found", which pushed the well observed stars down.

## Score (`vic/ranking.py`)

sqrt(physics) x sectors x host factor. Physics: occurrence x transit probability x recovery, over 6 planet sizes and 5 periods.

| Part | Source |
|---|---|
| Recovery by number of transits and expected SNR | measured: the truth campaign's injections (`vic/ranking.json`) |
| Noise by magnitude | measured: CDPP of the searched stars |
| Occurrence, higher for M dwarfs | rounded literature values, written from memory; not fitted here |
| Sectors | once more as a factor: sorts our leads better than physics alone (63% against 57%) |
| TOI hosts x 3 | measured 5, from 6 leads only |

Sector count alone sorts as well as the score. The score is used because it also orders stars with equal sector counts and knows noise and star size.
Not added, because our data show no gain: an extra M-dwarf bonus (0.13 leads per 1,000 against 0.17 for other stars), an extra bonus from 5 sectors up (the sector factor covers it), a cadence factor.
RUWE is not in the Candidate Target List and is checked in the review. Tier 1 is the searchable dwarf cut without RUWE; everything else waits until tier 1 is used up.

The form was chosen on the same 60 leads, so the table flatters it. The test that counts is the lead rate of the first stars searched in the new order.

## Stars searched before

They compete with what a new search adds, in the same ranking:

- New sectors: the score now minus the score at the last search. v2 and v3 used all published data of 99.9% of their stars; 584 have more today. A star comes back at the earliest 30 days after its last search.
- Changed rules: 16% of the score, for stars with 30-minute data searched before decision 0032 went live (288,940 stars; 64 planets instead of 55 in its test).

## Queue

The feeder ranks all 3,977,394 stars once a day, after every target refresh, and when less than 24 h of work is queued. It renews the rank of every queued star and adds the best ones. `targets.py` and `rank.py` no longer set the order.

| 100,000 stars | Predicted leads per 1,000 | Sectors per star |
|---|---|---|
| Last ones searched before the feeder | 0.14 | 5.1 |
| Next ones in the order of 0035 | 0.26 | 10.7 |
| Next ones in the new order | 0.49 | 23.3 |
| The best 10,000 of them | 1.21 | 36.6 |

Cost: more sectors per star mean more downloads, so fewer stars per hour at first.

Re-searched stars can repeat a lead they already have (about 50 of the next 100,000 stars); count new finds without them.

Result: gate 20261216T1746Z-e6ba54134226 passed, equal to the baseline (124 known kept against 125, escapes 2 and 2). Live 2026-12-16 18:40 UTC; 30-minute watch clean at 19:11 UTC, no restarts. First 925 stars: 20 CANDIDATEs, 17 of them with periods under a day.

## Check of the sub-day candidates

Most look like pulsating or binary stars: large, hot stars with dips lasting a third to a half of the period. The search finds these more easily in stars with 40 sectors, so the raw candidate rate overstates the new order. Count leads that pass the review, with periods of at least 1 day.
The table in "Finding" left out stars of 2-3 solar radii. Checked afterwards: those 45,619 stars gave 10 leads, 7.8 predicted, so they keep their place.
Open: 41 candidates with a dip longer than 30% of the period have passed the review (33 SHORTLIST, 8 STRONG). A limit needs its own decision and test.
