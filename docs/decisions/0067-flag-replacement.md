# 0067: replace the three vetting flags that fail A4 with red-noise- and trial-corrected tests

Date: 2026-12-23. Status: proposed.

## Problem (measured, 0066)
On 296 TFOP-confirmed planets at the catalogue ephemeris: variable-star flags 5.1% (95% 3.1-8.2), secondary 3.0% (1.6-5.7),
odd/even 2.7% (1.4-5.2); A4 allows 2%. They also catch the most false positives (25.0%, 21.9%, 8.8% of 228 TFOP FPs), so
dropping them is not an option. Diagnosis from vet.py: all three use white-noise errors only; the secondary test takes the best
of 41 trial phases without a look-elsewhere correction; variable-star compares a phase-binned chi-square to white noise, so any
correlated noise passes 5 sigma on long baselines. Two of the confirmed planets flagged have secondaries of 220 and 73 ppm on
sub-Neptunes (physically impossible as occultations), and one (TOI-4399.01) has a negative depth at the catalogue ephemeris
(stale ephemeris; a measurement limit stated with the result).

## Candidate replacement (published method)
The Kepler Robovetter model-shift tests (Rowe et al. 2015; Mullally et al. 2015; Coughlin et al. 2016; Thompson et al. 2018),
as adapted for TESS in LEO-Vetter (Kunimoto et al. 2025, leo_vetter 1.2.0, already installed): significance relative to the
red-noise ratio F_red, a false-alarm threshold sigma_FA = sqrt(2) erfcinv(T_dur / P) for the number of independent phases, and a
planet-like exemption for secondaries (depth < 10% of the primary, geometric albedo < 1). Mapping:
odd/even -> LEO `odd_even`; secondary -> LEO `secondary`; variable-star -> LEO `sinusoidal` (SWEET: sine fit at P, P/2, 2P;
Thompson et al. 2018). Default LEO thresholds, not tuned on our data.

## Evaluation plan (fixed now)
1. Development (0066 sample, already seen): compute the LEO tests on the same light curves and ephemerides; report both versions.
   Allowed here: choosing the mapping above and finding bugs. Not allowed: changing any threshold.
2. Validation (independent, pre-registered): sample_flagval_0067.preregistered.json, sha256
   bd59a8f50b262cdb472d7f6ac601af45a8aee4944a8187b9385f42742a694ce3 (300 CP/KP + 300 FP, seed 20261228, excludes 0066 and all
   other samples). A replacement is adopted only if on this set it (a) fires on <= 2% of confirmed planets (point estimate; the
   upper 95% bound is reported) and (b) its catch rate on FPs is not lower than the old flag's beyond the paired 95% interval,
   or the old flag fails (a) by itself. Otherwise the old flag stays, and the failure is reported.
3. Then, as for every method change: trial gate, regression gate, flow calibration F3/F4 not worse.

## Validation result (0067 draw, production detrending arm of the 0070 paired run), judged 20:22 UTC by the rule above

| Flag | CP/KP flagged: v1 -> LEO (95% upper) | TFOP FPs caught: v1 -> LEO | Verdict |
|---|---|---|---|
| variable-star -> LEO sinusoidal | 21 (7.1%) -> **3 (1.0%, upper 2.6%)** | 52 -> 23 of 233 | **ADOPT** (a) met; (b) catch lower, but the old flag fails (a) |
| odd/even -> LEO odd_even | 11 (3.7%) -> 7 (2.4%, upper 4.4%) | 20 -> 29 | not adopted: (a) 2.4% > 2% |
| secondary -> LEO secondary | 13 (4.4%) -> 27 (9.1%) | 57 -> 94 | not adopted: (a) fails, worse on planets (p = 0.008) |

Implemented as switch leo_variable_star (analyze.py; if LEO cannot run the v1 flag stays). Next: trial gate, then regression gate.
odd/even and secondary stay v1 and stay failing under A4; next iteration for them follows the research report (red-noise errors and
a look-elsewhere correction for the secondary scan; LEO's secondary was measured on Vic's 1-day-median light curve, which leaves red
noise that LEO's thresholds do not expect).

## Trial gate (leo_variable_star on, frozen worktree 2b8c532, finished 01:06 UTC): PASSED
Known TOIs kept 152 of 210 (= 0080 baseline 152), scrambled 4.10 = 4.10, inverted 0.00, 1,288 searches at 8.84 s; wall 251 min
(machine contention, not the change). Population check (0083): LEO sinusoidal on 1,407 CP/KP 1.6% (upper 2.2%, UNRESOLVED) vs
the v1 flag 8.0% (FAIL). **ADOPTED** (variable-star -> LEO sinusoidal only; odd/even and secondary go to 0081): switch on.
A4 for variable-star stays UNRESOLVED pending the injection measure (decision 0086).
