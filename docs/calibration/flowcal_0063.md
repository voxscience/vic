# Flow calibration (decision 0063) - 2026-12-23 06:39 UTC

Copies: 1050 on 150 host stars. Errors: 0.

## Stage funnel

| Copy type | Copies | Found at its period | CANDIDATE after search | SHORTLIST after review |
|---|---|---|---|---|
| planet | 300 | 47 (15.7%) | 27 (9.0%) | 27 (9.0%) |
| eb_secondary | 150 | 134 (89.3%) | 33 (22.0%) | 28 (18.7%) |
| eb_oddeven | 150 | 138 (92.0%) | 12 (8.0%) | 4 (2.7%) |
| eb_grazing | 150 | 150 (100.0%) | 29 (19.3%) | 0 (0.0%) |
| invert (noise) | 150 | - | 0 (0.0%) | 0 (0.0%) |
| scramble (noise) | 150 | - | 0 (0.0%) | 0 (0.0%) |

For planets the right-hand columns are completeness (higher is better); for binaries and noise they are the
share that got through (lower is better).

## Per-check table: how often each check fires, by copy type (copies found at their period)

| Check | planet (n=47) | eb_secondary (n=134) | eb_oddeven (n=138) | eb_grazing (n=150) |
|---|---|---|---|---|
| search: too-large(EB?) | 0% | 1% | 4% | 75% |
| search: odd/even | 0% | 6% | 59% | 1% |
| search: secondary | 0% | 32% | 13% | 0% |
| review: very strong giant-size signal that never became  | 0% | 4% | 5% | 15% |
| search: repeat-of-earlier-signal | 0% | 0% | 11% | 0% |
| search: centroid | 2% | 1% | 7% | 0% |
| search: variable-star | 0% | 4% | 1% | 0% |
| search: systematic-period | 0% | 1% | 1% | 1% |
| review: radius 22.6 Re | 0% | 0% | 1% | 1% |
| review: radius 23.2 Re | 0% | 0% | 0% | 1% |
| review: radius 24.6 Re | 0% | 0% | 0% | 1% |
| review: radius 22.7 Re | 0% | 0% | 0% | 1% |
| review: radius 23.1 Re | 0% | 0% | 0% | 1% |
| review: radius 23.8 Re | 0% | 0% | 0% | 1% |

Read across: on planets a check should fire rarely (false flags; trust standard A4: at most 2%); on the binary
type it targets it should fire often (catch rate). Review reasons apply only to copies that reached review.

Not covered: deep checks (difference images, TRICERATOPS) need pixels; see the 0058/0062 calibrations.

## Pass marks (decision 0063)

Copies recorded: 1050 of 1050. Complete.

### all hosts

| Test | Result | Pass mark | Verdict |
|---|---|---|---|
| F1 completeness | 27 of 300 injected planets at SHORTLIST (6.3%-12.8%); 47 found at their period | measured only | - |
| F3 search: centroid | fires on 1 of 47 planets (2.1%; 95% up to 11.1%) | <= 2% | too few |
| F2 strong planets kept | 4 of 27 with SNR >= 12 lost; 4 not through a check that passes F3 | 0 | FAIL |
| F3b self-demotion | 0 of 47 found planets demoted by a later signal and lost | 0 | pass |
| F4 eb_secondary | 28 of 150 at SHORTLIST | 0 | FAIL |
| F4 eb_oddeven | 4 of 150 at SHORTLIST | 0 | FAIL |
| F4 eb_grazing | 0 of 150 at SHORTLIST | 0 | pass |
| F5 scramble | 0 of 150 CANDIDATE (0.0%-2.5%), 0 SHORTLIST | < 3 CANDIDATE, 0 SHORTLIST | pass |
| F5 invert | 0 of 150 CANDIDATE (0.0%-2.5%), 0 SHORTLIST | 95% lower bound <= 3%, 0 SHORTLIST | pass |
| F2 loss | TIC 149180088 planet_a SNR 14.2: search: WEAK | - | - |
| F2 loss | TIC 162522488 planet_a SNR 59.2: search: centroid | - | - |
| F2 loss | TIC 288961846 planet_a SNR 12.2: search: WEAK | - | - |
| F2 loss | TIC 352503620 planet_a SNR 12.6: search: WEAK | - | - |

### without the 2 smoke hosts

| Test | Result | Pass mark | Verdict |
|---|---|---|---|
| F1 completeness | 27 of 296 injected planets at SHORTLIST (6.3%-12.9%); 47 found at their period | measured only | - |
| F3 search: centroid | fires on 1 of 47 planets (2.1%; 95% up to 11.1%) | <= 2% | too few |
| F2 strong planets kept | 4 of 27 with SNR >= 12 lost; 4 not through a check that passes F3 | 0 | FAIL |
| F3b self-demotion | 0 of 47 found planets demoted by a later signal and lost | 0 | pass |
| F4 eb_secondary | 28 of 148 at SHORTLIST | 0 | FAIL |
| F4 eb_oddeven | 3 of 148 at SHORTLIST | 0 | FAIL |
| F4 eb_grazing | 0 of 148 at SHORTLIST | 0 | pass |
| F5 scramble | 0 of 148 CANDIDATE (0.0%-2.5%), 0 SHORTLIST | < 3 CANDIDATE, 0 SHORTLIST | pass |
| F5 invert | 0 of 148 CANDIDATE (0.0%-2.5%), 0 SHORTLIST | 95% lower bound <= 3%, 0 SHORTLIST | pass |
| F2 loss | TIC 149180088 planet_a SNR 14.2: search: WEAK | - | - |
| F2 loss | TIC 162522488 planet_a SNR 59.2: search: centroid | - | - |
| F2 loss | TIC 288961846 planet_a SNR 12.2: search: WEAK | - | - |
| F2 loss | TIC 352503620 planet_a SNR 12.6: search: WEAK | - | - |


## Analysis added 2026-12-23 (eb_secondary leakage, from flow.jsonl; expected secondary SNR = search SNR x depth ratio)

| Secondary/primary depth ratio | Found | Flagged "secondary" | Reached SHORTLIST | Median expected secondary SNR |
|---|---|---|---|---|
| 0.05-0.10 | 36 | 0 | 11 | 4.8 |
| 0.10-0.15 | 25 | 0 | 10 | 6.6 |
| 0.15-0.30 | 41 | 19 | 6 | 13.4 |
| 0.30-1.00 | 32 | 24 | 1 | 28.9 |

Vic's secondary flag (vet.py:155) also requires the secondary to be deeper than 15% of the primary, so no binary below that ratio
can be caught, whatever its significance. Expected secondary SNR of the 28 binaries that reached SHORTLIST: 1.2-7.5 (median 3.6);
about a third are above 5 and would be within reach of a significance test with a look-elsewhere threshold (LEO-Vetter MS4-MS6,
FA1 ~ 4.7-5.1); the rest are below TESS photometric detectability and need other evidence (pixel tests, TRICERATOPS, radius).
Under decision 0069, F4 is reported as a rate with its 95% interval: 28 of 148 (18.9%) without the smoke hosts.
