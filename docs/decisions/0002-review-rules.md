# 0002 Fix over-strict second-pass review rules

Date: 2026-12-13.

Test: the second-pass review run on 168 known TOIs that the detector recovered in the 200-star benchmark
(tools/review_bench.py), as if they were new candidates.

| Rule | Fired on known TOIs (old) | Change |
| --- | --- | --- |
| A Gaia neighbour could cause the dip | 126 of 168 (75%), sole reason for 68 | Now a warning; difference imaging and TRICERATOPS NFPP decide |
| Transit shape implies wrong star density | 21 of 168 | Use the b = 0 maximum density; reject only below 1/6 of catalogue (binning biases density low: Kipping 2010) |
| Depth differs between sectors, p < 1e-3 | 14 of 168 | Threshold p < 1e-6 |
| Radius above 16 Earth radii | 32 of 168 | Limit 22 Earth radii |

Result: known TOIs passing the review rose from 29 of 168 to 144 of 168. The 254 candidates rejected under the
old rules were cleared for re-review.
