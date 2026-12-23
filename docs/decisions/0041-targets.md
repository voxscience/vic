# 0041 Reachable targets for v4

Date: 2026-12-20 (UTC). Status: accepted.
("yes - factor that into the rest of the project plan"). Changes what the scoreboard measures against; changes no search, review or tier rule.
Decision 0008 (16 criteria, GOLD/SILVER/BRONZE) is unchanged: no target here is ever met by loosening it.

## Why
The manifest goal "1.0 GOLD per 1,000 stars searched" means about 680 GOLD today (we have 1) and cannot be reached on any hardware.
Measured on 2026-12-20:
- GOLD is limited by vetting data, not by searching: 26 of 27 SILVER lack a difference image (A2); 16 are short on D2 and 16 on A1;
  Gaia star_props has 0 rows; the D3 false-alarm test last ran 2026-12-15; tiers were last scored 2026-12-17.
- Speed is limited by code, not hardware: hunt is one process at about 120% CPU, GPU about 15%. Rule C costs 1.22 s per star against
  0.57 s without it; 3,600 / 1.22 = 2,950 stars/h and 3,600 / 0.57 = 6,300 stars/h, which match v3 today and v2.
- Yield per 1,000 falls as the feeder moves to fainter stars (forecast leads per 1,000: 0.24 on 2026-12-16, 0.10 on 2026-12-20).
  Strict per 1,000: 2-minute reference list 0.702 (549,506 stars); feeder stars 0.476 (132,297); all 0.650.
  A target on all stars would fall however good the method, so the yield target uses a fixed sample.
- Stars left: pool 3,384,959 + queue 415,028. At 5,000 stars/h that is about 32 days; at 3,160 about 50.

## Targets (by the v4 release, aimed at 2027-01-20)
| # | Measure | 2026-12-20 | Target | Long-term |
|---|---|---|---|---|
| T1 | GOLD candidates (count, decision 0008) | 1 | 10 | - |
| T2 | SILVER held back only by missing data (A2, Gaia, D3, TRICERATOPS) | 26 of 27 | 0 | - |
| T3 | Stars/h, 24 h mean | 3,163 | 5,000 | 6,300 (v2) |
| T4 | Strict per 1,000 on the 2-minute reference list | 0.702 | hold >= 0.70; v4 re-search aims higher | 1.0 |
| G | Guards: sensitivity (strong) and reliability on the gate | 0.829 / 0.546 | no worse; toward 0.90 / 0.97 | 0.90 / 0.97 |

T1 is an estimate (about a third of SILVER converting once their checks exist, plus some of the 312 waiting reviews). If M3 converts fewer,
the scoreboard shows which criterion blocks them and the target is revised by a new entry, never by easing 0008.

## Measurement
/var/lib/vic/scoreboard/scoreboard.py (read-only, independent of the vic package): stage table, targets line, strict yield split
into reference (state/twomin_targets.parquet) and feeder stars. history.csv columns gold_per_1000, strict_ref_per_1000, stars_h_last,
stars_h_24h, stages_red.
