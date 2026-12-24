# 0081: odd/even and secondary flags with red-noise errors and a look-elsewhere-corrected secondary threshold

Date: 2026-12-23 (UTC). Status: proposed.
Pass marks fixed before any run on real data.

## Why

Validation (0067 draw): v1 odd/even flags 3.7% and secondary 4.4% of TFOP-confirmed planets; their LEO-Vetter replacements did not
pass (2.4%, 9.1%). Both v1 tests use white-noise errors only, and the secondary takes the best of 41 phases with a fixed 5-sigma
threshold (no trials correction) - the two defects named in the research report (private, round 2) and L16.

## Change

- Each transit's depth error includes the correlated noise on the transit timescale, sig_r (Pont et al. 2006; the same estimate as
  Vic's red-noise SNR and LEO-Vetter): odd/even uses those errors; the secondary depth error adds sig_r^2 / N_transits.
- Secondary threshold: Bonferroni over the ~0.5 P / D independent phase windows in 0.25-0.75, at the one-sided 5-sigma level.
- Effect-size conditions (20% depth difference; secondary > 15% of the primary) unchanged.
Known limit: sig_r is measured out of transit, so a strong secondary eclipse adds to it slightly.

## Pass marks (adoption rule as decision 0067; A4 verdict separately by decision 0069 bounds)

1. Development, 0066 draw, paired: report per flag.
2. Validation on the 0080 draw (sample_flagval_0080, sha256 faeaad65..f586; so far used only to judge the centroid flag, never to
   develop odd/even or secondary - declared here before running): each flag is adopted if it fires on <= 2% of CP/KP (point
   estimate; upper bound reported) and its FP catch is not lower beyond the paired 95% interval, or the old flag fails the 2% itself.
3. Trial gate; flow calibration F4 (simulated binaries) not worse.

## Development result (0066 draw), 20:28 UTC (report only)

| Flag | CP/KP: v1 -> 0081 | TFOP FPs caught: v1 -> 0081 |
|---|---|---|
| odd/even | 8 (2.7%) -> 4 (1.4%) | 20 -> 11 of 228 |
| secondary | 9 (3.0%) -> 2 (0.7%) | 50 -> 33 of 228 |
Validation (0080 draw) running.

## Validation result (0080 draw, 186 CP/KP + 156 FP measured), 20:29 UTC

| Flag | CP/KP: v1 -> 0081 (one-sided 95% upper) | FP catch: v1 -> 0081 (discordant, McNemar p) | Pass mark 2 |
|---|---|---|---|
| odd/even | 5 (2.7%) -> 3 (1.6%, upper 4.1%) | 17 -> 12 (-5/+0, p = 0.062) | **ADOPT**: <= 2% and catch not lower beyond the interval |
| secondary | 7 (3.8%) -> 2 (1.1%, upper 3.3%) | 38 -> 24 (-14/+0, p < 0.001) | **ADOPT** under the second clause: the old flag fails 2% itself |
Cost stated plainly: the secondary flag catches 14 fewer TFOP false positives of 156 (24.4% -> 15.4%). A4 verdict under 0069 for
these two flags: UNRESOLVED (point estimates under 2%, upper bounds 4.1% and 3.3% above it); a PASS needs more confirmed planets
than remain unused. Next: trial gate (switch flags_red_noise), queued after the 0067 gate; flow F4 rerun after adoption.

## Trial gate (flags_red_noise on, worktree 615cafd, finished 02:47 UTC 2026-12-24): FAILED
Known TOIs kept 152 -> 159 of 210; scrambled false alarms 2 -> 5 of 488 copies (4.10 -> 10.25 per 1,000): gate fails.
Diagnosis (L36): all 5 escapes (and both baseline escapes) are scrambled copies of two TOI hosts, TOI-6757.01 (4 copies) and
TOI-4224.01 (1), both PC: their real periodic signals survive scrambling. The v1 secondary flag stopped them (secondary 6.0 and
6.2 sigma); the 0081 secondary does not (4.1 and 3.4 sigma). They may be eclipsing binaries, which would make this an EB leak
rather than a noise false alarm. **Not adopted**; switch stays off. A gate rule is not loosened to pass a change. Next: (1) the
TFOP FP catch of the 0081 secondary was already lower (38 -> 24 of 156); (2) propose a secondary test with a planet-occultation
allowance (same physics as 0087) instead of a weaker threshold.
Checked (dev part of 0083, 981 CP/KP / 735 FP): adding the planet-occultation allowance (albedo Ag > 1) to the v1 secondary
does not help: all 55 flagged confirmed planets imply Ag > 2 (their "secondaries" are noise at a few % of the depth, which a
close-in orbit turns into a large albedo); FP catch 168 -> 162. The planet losses are an error-model problem (red noise), and
the red-noise fix lets two TOI-host signals through. Open: a secondary test whose error comes from the data at many phases
(model-shift style, Coughlin 2017 / LEO-Vetter MS) with a look-elsewhere correction, judged on CP/KP and on these two hosts.
