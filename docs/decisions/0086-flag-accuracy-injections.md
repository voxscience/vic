# 0086: flag accuracy measured on injected planets; too-few-transits becomes a class, not a rejection

Date: 2026-12-23 (UTC, protocol fixed 22:51 before any injection result).
Status: proposed. Source: docs/calibration/GAP_ANALYSIS.md, cross-cutting finding and A4.

## Problem
A4 asks that no flag rejects more than 2% of known planets, judged by the one-sided 95% upper bound (0069). All 1,407
TFOP-confirmed TESS planets with 2-minute data are already measured (0083): a flag with a true rate of 1.3-2% cannot be
shown to pass on them. Three flags are UNRESOLVED (variable-star, one-transit-dominates, too-few-transits).

## Method (field practice: Thompson et al. 2018 §3-4 measure Robovetter completeness on ~146,000 injected transits;
Kunimoto et al. 2025 §5 measure LEO-Vetter on injections)
1. Hosts: the pre-registered A5 sample (1,000 searched stars with no candidate, TOI, known planet or EB; sha256 f52a453dcc0053376b485701ba131e5a0b54b02e6c3138af06fa9ae482dd4f8f).
   10 planets per host, truth.inject streams flaginj1..flaginj10 (batman, quadratic limb darkening, log-uniform period and
   radius, uniform b < 0.9). Tool: tools/flag_inject.py (sha256 b0d592165bd4fae9b1352086247b43e4cba4bc0acfcfdb43251ff950f5b3f898).
2. Measured population: injections the search would see, i.e. red-noise SNR at the injected ephemeris > 10.5 (the CANDIDATE
   limit) and at least one transit in the data. Flags only cost planets that are detected.
3. Light-curve flags judged here: odd/even, secondary, variable-star, one-transit-dominates, not-in-both-halves,
   systematic-period, too-few-transits. Astrophysical flags (centroid, too-large, duration-vs-star) are consistent with the
   host by construction in injections and stay judged on confirmed planets.
4. Rule evaluated: the release-candidate rule of each flag (as read on the holdout in 0083). No threshold is chosen on these data.

## Pass marks (fixed now)
- Per flag: rejection rate on measured injections, one-sided 95% upper bound <= 2% -> PASS; lower bound > 2% -> FAIL.
- A4 for a light-curve flag is PASS when it passes here AND its confirmed-planet rate is not FAIL; astrophysical flags need the
  confirmed-planet PASS.
- Disclosed limits: injections are planets on quiet-ish hosts with circular orbits; real planets around active stars are
  under-represented, so the confirmed-planet number is always reported beside the injection number.

## too-few-transits as a class (proposed; judged separately)
A signal with fewer than 3 transits in Vic's data is not evidence of a false positive: SPOC TPS reports TCEs with 2 transits
(Twicken et al. 2016 §2.3). Proposed: such signals get status TWO_TRANSIT (period ambiguous) - never rejected, never top tier,
listed separately for follow-up. A4 then no longer counts it as a rejecting flag. Pass marks: (1) on the population, every
CP/KP that today ends as too-few-transits ends TWO_TRANSIT; (2) no TWO_TRANSIT object reaches a graded tier above BRONZE;
(3) trial gate and regression gate.

## Result (03:47 UTC, 2026-12-24): passes by the rule, but the injection test is shown to be insensitive -> A4 not recorded PASS
10,000 injections (9,848 measured; 972 with SNR_red > 10.5 on 457 hosts; median 64 transits):
| Flag | rule judged | injections flagged (upper) | confirmed planets (0083) |
|---|---|---|---|
| odd/even | 0081 | 0/972 (0.31%) | 1.2% (1.8%) PASS |
| secondary | 0081 | 0/972 (0.31%) | 0.9% (1.5%) PASS |
| variable-star | LEO sinusoidal | 1/972 (0.49%) | 1.6% (2.2%) UNRESOLVED |
| one-transit-dominates | production | 2/972 (0.65%) | 1.5% (2.1%) UNRESOLVED |
| not-in-both-halves | production | 3/972 (0.80%) | 1.35% (1.98%) PASS |
| systematic-period | production | 5/972 (1.08%) | 0.3% PASS |
| too-few-transits | production | 12/972 (1.99%) | 2.1% (2.8%) UNRESOLVED |
**Control that fails the method:** the v1 flags, which fire on 5.2% (odd/even), 7.0% (secondary) and 8.0% (variable-star) of
confirmed planets (FAIL), also pass here (0.31%, 0.51%, 0.72%). Injections of clean circular planets on quiet hosts do not
reproduce what makes real planets trip these flags (stellar activity, contamination, real red noise around planet hosts,
grazing and eccentric orbits). A test that cannot fail a known-bad flag cannot certify a good one. By the letter of the rule
above the three UNRESOLVED flags would PASS; I do not record that. **A4 stays UNRESOLVED**; the injection numbers are kept as a
lower bound. Lesson L35. Next option (GAP_ANALYSIS A4): injections into the light curves of confirmed-planet hosts with the
real planet masked, which keeps the host's own noise and activity.
