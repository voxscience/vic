# 0006 Adaptive biweight detrending (Phase 2, council improvement: detrending)

Date: 2026-12-14 (UTC). Status: built behind a switch, OFF.
awaiting a trial gate.

## Problem

v1 detrends every star with a 1-day centred running median. A filter removes any dip longer than about a third
of its window. The longest transit a planet can show depends on stellar density and period
(T14 ~ P / (pi a/R*), a/R* = 4.206 P^(2/3) rho^(1/3)): about 8.5 h for a Sun-like star at 100 d, 13 h at a year,
and longer for low-density stars. These are exactly the long-period small planets Vic is best placed to find
(decision 0004 context: both new signals were 16-30 d).

## Measurement (tools/detrend_study.py, state/detrend_study.ecsv)

Synthetic 27-d light curves, 10-min bins, 200 ppm white noise, 1000 ppm transits, 6 seeds. Share of depth kept:

| star | transit | v1 median 1 d | biweight 1 d | biweight 1.5 d | biweight 2.5 d |
|---|---|---|---|---|---|
| quiet | 8 h | 0.86 | 0.83 | 0.98 | 0.99 |
| quiet | 13 h | 0.27 | 0.45 | 0.73 | 0.98 |
| quiet | 18 h | 0.10 | 0.07 | 0.50 | 0.90 |

Out-of-transit scatter (ppm) by window, which is the cost of a long window on a variable star:

| star | biweight 0.5 d | 1 d | 1.5 d | 2.5 d | v1 median 1 d |
|---|---|---|---|---|---|
| quiet | 200 | 200 | 200 | 201 | 201 |
| 0.1% / 6 d | 200 | 204 | 214 | 262 | 204 |
| 0.3% / 6 d | 201 | 218 | 261 | 463 | 212 |
| 0.3% / 2 d | 244 | 586 | 1374 | 2577 | 508 |

Findings: (1) on quiet stars v1 loses most of any transit longer than ~8 h; (2) biweight keeps as much depth
as the median at the same window or more for transits up to ~13 h, and is robust to transits and flares (Hippke et al. 2019, AJ 158, 143);
(3) on variable stars a long window lets the variability through and noise rises faster than depth is gained.
No single window is right for every star.

## Decision

With [phase2] detrend_biweight_adaptive on, each star gets a wotan biweight filter whose window is the longest
of 0.5, 0.75, 1, 1.5, 2, 2.5 d that is (a) at most 3 x the longest transit the star can show at the longest
searchable period (stellar density from TIC radius; Hippke et al. 2019 recommend ~3 x T14), and (b) raises the
residual scatter by no more than 10% over the 0.5-d window. In the study this picks the best or near-best window
for each case. The chosen method and window are stored per star (results.note).

The switch stays off until a trial gate (VIC_TRIAL_SWITCHES=detrend_biweight_adaptive tools/gate.py)
shows injection recovery at least as good as baseline with no rise in false candidates. Trial gates are
recorded with their settings hash, never certify production, and are excluded from the threshold study.

Note: the gate's truth set injects 0.7-4 Re planets at 1-100 d; long-duration transits are a minority there, so
the gate tests "does no harm" more than "how much it gains". A targeted injection set at long durations is the
follow-up if the trial passes.

## Real light curves (tools/long_transit_study.py, state/long_transit_study.ecsv/.json, 2026-12-14)

60 TOI-host stars from the benchmark with at least 300 d of coverage; one injected planet each (production
injection code, P 20-100 d, Rp 1.5-3.5 Re, seed 20261214, at least 3 transits in the data); the same injected
light curve detrended both ways and searched with the identical pipeline. Development run, no database writes.

Recovery (identical in two runs):

| set | v1 median: CANDIDATE | biweight adaptive: CANDIDATE | found at any verdict (median / biweight) |
|---|---|---|---|
| all | 10 / 60 | 10 / 60 | 13 / 12 |
| transit < 8 h | 10 / 45 | 10 / 45 | 12 / 11 |
| transit >= 8 h | 0 / 15 | 0 / 15 | 1 / 1 |

No planet was found by one method and missed by the other (paired n = 60). Null result for recovery.

Signal kept at the true ephemeris (no search; median over stars):

| set | depth kept, median filter | depth kept, biweight | transit SNR ratio biweight / median |
|---|---|---|---|
| all | 0.68 | 0.69 | 0.98 |
| transit < 8 h | 0.70 | 0.66 | 0.97 |
| transit >= 8 h | 0.61 | 0.82 | 1.12 |

Reading: on real data the adaptive biweight keeps more of long transits (+12% SNR for >= 8 h) and slightly less
for shorter ones (-3%), so the overall effect is about neutral. The long-transit planets in this sample are not
lost to detrending alone: with few transits and 1.5-3.5 Re they sit below the search thresholds either way.
The threshold study (decision 0004/0005) is the more promising route for them. Next step for detrending, if
pursued: use the biweight window only where it helps (long possible transits on quiet stars) and the v1 filter
elsewhere, and test that combination through a trial gate.

## Outcome (2026-12-14)

The switch stays OFF. The rule for turning it on required a measured gain; the real-light-curve study shows the
method is about neutral overall, so the planned trial gate (70 min of GPU time) was not run: it could not change
the decision. The code and the trial-switch mechanism are kept (gated with the switch off) for the follow-up
described above.
