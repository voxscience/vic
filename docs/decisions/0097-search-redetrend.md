# 0097: re-fit the trend after each found signal is masked (A2 root cause)

Date: 2026-12-24 (UTC 17:03). Status: development.

## Evidence
Research (reports/Vic A2 A3 C1 remediation.md): a running median fitted with transits in the data is pulled down within about
half a window of each transit; after the transits are masked the next search finds a broad false dip about half an orbit away
(simulation: phase 0.495, 18-21.5 h, SNR 7-9 on white noise; control without transits SNR 3.0). Wotan (Hippke et al. 2019
sec. 5.4) recommends masking in-transit points before detrending; Kepler DV removes the fitted transits before each multiple-
planet search (Twicken et al. 2018; Li et al. 2019 sec. VIII). Vic detrended once (prep.prepare) and only masked afterwards.
Check on TOI-1916.01 (KP, A2's one remaining case), v5 release config: without re-fit -> WEAK, demoted by an 18.4 h dip at phase
0.48 labelled a residual; with re-fit (prep.redetrend on the remaining points after each mask) -> CANDIDATE; the 18.4 h dip is
gone. This one case was seen when designing the fix (disclosed).

## Rule
After each found signal is masked (3 x box duration, 0093), the trend is fitted again to the remaining points (same detrender
and window), and the next search runs on that light curve. The first search is unchanged.

## Pass marks (fixed now, before any population result)
1. v5 population (2,764 TOIs, paired with ~/rule-root-popv5): TFOP FPs reaching CANDIDATE, no significant rise (one-sided
   McNemar p >= 0.05); CP/KP reaching CANDIDATE not fewer (p >= 0.05 for a fall).
2. A2 = 0 CP/KP demoted by a mask residual; A4 total flag loss upper bound still <= 5%.
3. Trial gate (benchmark, injections, null copies with the 0095 leak rule) and the regression gate.

## Result (2026-12-24 20:17 UTC): NOT ADOPTED
Population run stopped at 1,954 of 2,764 paired TOIs once mark 1 had failed decisively: CP/KP reaching CANDIDATE 942 -> 931
(1 gained, 12 lost; one-sided McNemar p = 0.0017; FPs 7 gained, 7 lost). Two new A2 demotions. Cause and replacement: 0097b.
