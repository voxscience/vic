# 0077: difference-image offset judged with a systematic floor and three outcomes

Date: 2026-12-23 (UTC). Status: proposed.
research_notes/Vic calibration loop round 3/difference_image_centroids.md (private).

## Defect fixed first (not a rule change; commit with tests/test_diff_image_per_transit.py)

vic/verify.py built each sector's difference image from one median over all in-transit and all out-of-transit cadences.
TESS pointing moves ~0.2 px between transits, so the pooled medians mixed pointings: on TOI-172 a motion dipole of 100-180 e/s per
pixel swamped a ~6 e/s transit and the difference-image SNR even came out negative. Now one difference image per transit (its own
flanking cadences), averaged; noise about each transit's own baseline, or the transit-to-transit scatter if larger (Twicken et al.
2018 sec. 3.4.1; Bryson et al. 2013). On the 4 confirmed planets that 0058 demoted for an offset: combined offsets 1.4-2.5"
(were 5.0-19.9"), 1.3-3.0 sigma without a floor and 0.5-1.0 sigma with it; every sector's difference peak on the target.

## Rule (proposed)

1. Systematic floor sigma0 = 2.5" added in quadrature to the combined offset error (SPOC DV for TESS: offsets under 7.5" are never
   significant at 3 sigma; Twicken et al. 2018, Guerrero et al. 2021 sec. 5.1.2). To be re-measured on Vic's own images.
2. Outcomes: inconclusive (Tmag < 7.5 saturation; fewer than 2 sectors with SNR >= 7 unless one has SNR >= 15; crowded or inverted
   image) -> no demotion; off-target only if > 3 sigma and >= 10.5" (0.5 px), or > 4 sigma and >= 5.3", consistent in direction
   across sectors (Thompson et al. 2018 app. A.5.1 analogue for TESS pixels); otherwise on-target. Until calibrated an off-target
   result sends the lead to review rather than demoting it (TESS-ExoClass practice).

## Pass marks (decision 0069 rule)

- Off-target calls on TFOP CP/KP planets: one-sided 95% upper bound <= 5% (0 of >= 59, <= 1 of 93).
- Catch rate on TFOP SG1 nearby eclipsing binaries with a known source, by separation; lower 95% bound >= 70% at >= 21".
Measured on samples not used before; 0058 is unblinded and serves only as the diagnosis above.

## Amendment 1 (2026-12-23, before any star of either draw was run): samples

Draw a (ops/calibration/sample_diffimg_0077.preregistered.json, sha256 cb7de2d6..6d17): 130 CP/KP and 37 FPs whose comment names
a source star (any FP comment with NEB/source/eclipse/offset and a TIC id). Superseded by draw b before running, because the
named-source population left after excluding all earlier samples is far too small for the catch-rate mark.
Draw b (sample_diffimg_0077b.preregistered.json, sha256 777773cd..17a1): the same 130 CP/KP and all 143 eligible FPs retired as
nearby eclipsing binaries (7 with a named source). Planet mark unchanged (graded on the 130). Catch rate: real NEBs are reported
(overall, and by separation where the source is named) but not graded, since 7 cannot bound a rate. The graded catch rate moves to
pixel-level injections: an eclipse injected into the pixel response of a Gaia DR3 neighbour inside the target pixel file, by
separation bin (the Kepler pixel-level injection approach, Christiansen et al. 2013; Coughlin et al. 2017 KSCI-19114 for the
centroid catch rates), lower 95% bound >= 70% at >= 21". The injection tool and its sample are pre-registered before running.

## Amendment 2 (2026-12-23, before the full run): resolved off-target case

A 4-object smoke run of tools/diffimg_bench.py on draw b (2 planets, 2 NEBs; all "inconclusive") showed a design gap: the offset is a
flux-weighted centroid inside the target's 3x3 box, so it cannot exceed ~1 px (21"), and a source further away leaves little signal
in that box at all. Added, from first principles and the Kepler practice (Thompson et al. 2018 app. A.5.1, resolved case): per sector,
the SNR of the difference signal around its own peak and the peak's distance from the target; off_target if the peak lies > 1.5 px
from the target in >= 2/3 of the sectors where it has SNR >= 7 (>= 2 such sectors, or 1 with SNR >= 15). The 4 smoke objects are
disclosed here and stay in the sample; no threshold was set from them. The 4 confirmed planets demoted in 0058 stay on_target.

## Result on draw b (2026-12-23 ~19:55 UTC; tools/diffimg_bench.py, commit 1166234)

| Sample | Measured | on_target | inconclusive | off_target | Old rule on the same per-transit images (> 3 sigma, no floor) |
|---|---|---|---|---|---|
| TFOP CP/KP planets | 129 of 130 | 75 | 54 | **0** (one-sided 95% upper 2.3%) | 43 flagged (33%) |
| FPs retired as NEB | 117 of 143 (26 without 2-min data) | 16 | 55 | **46** (39%; 95% 31-48%) | 55 flagged |

- Planet mark: **PASS** (0 of 129 off target; upper bound 2.3% <= 5%).
- Real NEBs (reported, not graded): 46 of 117 caught; 46 of 62 conclusive cases. Inconclusive mostly because the difference signal
  at the target is weak (39 with no sector at SNR >= 7). The old rule's 55 "catches" came with 43 of 129 planets flagged, so it
  did not separate planets from NEBs.
- Graded catch rate: pixel-level NEB injections (amendment 1), not yet run. Rule stays proposed until then and a trial gate.

## Amendment 3 (2026-12-23 ~20:05 UTC): NEB injection host draw a void

Draw a of the injection hosts (sample_neb_inject_0077, sha256 3cfcf49d..b4b5) took its hosts from the A5 sample, which are mostly
full-frame-only stars: 89 of 100 hosts had no target pixel file, so only 55 of 500 injections ran. Not graded; reported for the
record: at >= 1 px, 42 of 44 called off target; at 0.5 px, 1 of 11. Draw b (sample_neb_inject_0077b, sha256 56f3b50a..3a37):
100 hosts with 2-minute data, no known TOI, Tmag 8-13, not in any earlier sample, seed 20261232; same injections and pass mark.

## Result of the NEB pixel injections, host draw b (20:16 UTC): graded catch rate FAIL (narrowly)

| Separation | off_target | inconclusive |
|---|---|---|
| 0.5 px (10") | 1/99 | 89 |
| 1.0 px (21") | 31/100 | 65 |
| 1.5 px (32") | 67/100 | 33 |
| 2.0 px (42") | 93/100 | 7 |
| 3.0 px (63") | 99/99 | 0 |

Graded (>= 1 px): 290 of 399 = 72.7%, Wilson lower 95% 68.1% < 70% -> FAIL. No injected NEB at >= 1 px was called on_target
wrongly in excess: the misses are inconclusive, because each sector must reach SNR >= 7 at the target on its own, and a source 1-1.5
px away puts little signal in the target's 3x3 box while its peak is not yet > 1.5 px away. Next iteration (amendment 5, judged on
a fresh injection draw c; draw b is now development): combine sectors before the SNR gate. Planet mark (0/129) stands but must be
re-measured with any change.

## Amendment 5 (20:17 UTC, before any v2 result): combined sectors and the difference image's own centroid (rule "0077v2")

verify.diff_verdict_v2: sectors with SNR >= 3 around the difference peak are combined before the SNR gate (inconclusive only if the
root-sum-square SNR < 7 or saturated); the offset is the centroid of the difference image in a 3x3 window on its own peak, relative
to the target (Twicken et al. 2018 sec. 3.4 locate the source from the difference image itself); floor, thresholds and coherence
unchanged. Pass marks unchanged: (1) graded catch rate on injection draw c (sample_neb_inject_0077c, sha256 f04b66d1..99f6, 100
new hosts, seed 20261233), lower 95% >= 70% at >= 1 px; (2) off-target calls on confirmed planets, one-sided 95% upper <= 5%. No
fresh confirmed planets remain outside B2 and the 0080 validation draw, so (2) is measured on draw b (now development for v2,
reported as such) and judged independently by B2. Draw b of the injections is re-run with v2 as development.

## Result of v2 (20:26 UTC) and amendment 6 (v3), fixed before any v3 result

v2 on injection draw c (graded): >= 1 px 365 of 400 caught, Wilson lower 88.1% -> catch mark PASS. But on the confirmed planets
(draw b, development) v2 called **7 of 129 off target** (one-sided upper 10.0%) -> planet mark FAIL; v1 had 0 of 129. Diagnosis from
the 7: (i) in low-SNR sectors a single noisy pixel out-ranks the target's box, so the "peak" window lands next to the target;
(ii) the formal error 1 px / SNR understates the scatter of per-sector offsets, and with 6+ sectors random directions still pass
coherence 0.5; (iii) one planet (TOI-620.01) shows a steady 0.5 px offset from the catalogue position at SNR 8-10 in each sector.
v2 is therefore not adopted. v3 (verify.diff_verdict_v3): per sector the source window is the target's or the peak's box, whichever
has the higher SNR; the combined error is the larger of the formal error and the per-sector scatter (>= 3 sectors); off target only
if the thresholds are exceeded from BOTH the catalogue position and the out-of-transit photocentre (Thompson et al. 2018 app. A.5.1).
Pass marks unchanged; graded catch rate on injection draw d (sample_neb_inject_0077d, sha256 0a237825..e7af1, seed 20261234);
planets on draw b (development, as declared in amendment 5) and independently by B2.

## Amendment 7 (20:32 UTC): where an off-target lead goes

With the switch on, an off-target verdict no longer leaves the lead STRONG (which would be packaged by publish.py): deep.final_status
returns CHECK_PIXELS, held for a person to inspect the pixels, never packaged, counted as set aside in the funnel. Grading already
keeps it below SILVER (A2 needs not off_target). No threshold changes; covered by tests/test_deep_status.py.

## Result of v3 (20:35 UTC): both pass marks PASS -> adopted for the trial gate

- Planets (draw b, development as declared): off target 1 of 129 (one-sided upper 3.6% <= 5%) -> PASS (v2 7/129; old rule 43/129).
- Graded catch, injection draw d (fresh, pre-registered): >= 1 px 357 of 400, Wilson lower 85.8% >= 70% -> PASS
  (by separation: 0.5 px 25%, 1 px 71%, 1.5 px 89%, 2 px 97%, 3 px 100%; misses mostly inconclusive, not on target).
- Real TFOP NEBs (draw b): 47 of 117 off target, 45 on target, 25 inconclusive (old rule 55 off). Many TFOP "NEB" dispositions
  come from ground-based photometry resolving neighbours inside one TESS pixel (21"), which no TESS difference image can separate;
  stated as a limit, not counted against the rule.
- verify.run now records the v3 verdict and deep.py decides with v3 when the switch is on (CHECK_PIXELS hold, amendment 7).
  Independent planet check: B2. Stored packages from earlier releases lack the v3 fields and therefore read "inconclusive".

## Amendment 8 (20:41 UTC): combine sectors in the sky frame; injections fixed on the sky. The v3 grade on draw d is withdrawn.

Found while adding the error ellipse to the vetting sheet: verify.diff_verdict_v3 (and v1/v2) averaged per-sector offsets in each
sector's own pixel axes. Sectors on different cameras/CCDs (e.g. different years) point their pixel axes differently on the sky, so a
real neighbour's offsets partly cancel; this is a likely part of why only 47 of 117 real TFOP NEBs were called off target. The
injection test hid it: neb_inject put the simulated neighbour at a fixed pixel direction in every sector, not a fixed sky position.
Fix: diff_image records each sector's pixel-to-sky matrix (WCS, arcsec/px); diff_verdict_v3 rotates offsets to east/north before
combining (Twicken et al. 2018 sec. 3.4 work in the sky frame); neb_inject places the neighbour at a fixed separation and position
angle on the sky (NEB_SKY_FIXED=1, default). Unit test: a neighbour seen through 90-degree-rotated pixel axes stays off target.
Consequence: the draw d grade (lower 85.8%) was measured with pixel-fixed injections and is withdrawn as optimistic for hosts
observed on several cameras. Re-grade on injection draw e (sample_neb_inject_0082e, sha256 97353e8c..f0cf; fresh, never completed
for any rule) with the same pass marks; planets and real NEBs re-measured on draw b (development). The queued 0077 trial gate
will test this version.

## Result after amendment 8 (sky frame), 20:56 UTC: PASS on both marks; real NEB catch 47 -> 71 of 117

- Planets (draw b): 1 of 129 off target (upper 3.6%) -> PASS.
- Graded catch, injection draw e (sky-fixed neighbours, fresh): >= 1 px 361 of 398, Wilson lower 87.4% -> PASS
  (0.5 px 28%, 1 px 75%, 1.5 px 89%, 2 px 99%, 3 px 100%).
- Real TFOP NEBs (draw b): off target 71 of 117 (was 47 with pixel-frame combination), on target 21, inconclusive 25.
  The sky-frame fix recovered 24 real nearby binaries; the remaining on-target ones are consistent with neighbours inside ~10".

## Trial gate (diffimg_rule_0077 on, worktree 97a3461, finished 04:58 UTC 2026-12-24): FAILED on one unit test only
Known TOIs kept 152 -> 155 of 210, scrambled 4.10 = 4.10, inverted 0.00, 6.81 s per search. The failure: tests/test_deep_run_one.py
with the switch on - its fixture targets table had no tmag column, which 0077 reads (production schema has it). Fixture fixed
(2b02c36), test passes with the switch on and off. Gate re-run 0077b queued after the 0085 gate (05:03 UTC). Not adopted until it passes.

## Gate plan changed (2026-12-24)
The 0077b re-run was replaced by one combined gate with 0085 and every adopted switch on; see the 0085 record.

## Combined trial gate (93ea636, 2026-12-24 06:13-09:34 UTC): FAILED, on two defects outside the rule
Unit tests 2 failed (not switch-aware, L42; fixed 31c6eb3). Escapes 8 vs baseline 2: all 8 are the hosts' own catalogued TOIs
(TOI-6757.01, 4224.01, 3339.01, 4393.01) at their periods; clean escapes 0 (decision 0095). Everything else passed: injection
recovery 0.13 vs 0.11, false CANDIDATEs 1 = 1, completeness SNR>=9 0.681 vs 0.441, known found 195 vs 168, kept 165 vs 125.
Re-gated within the v5 trial gate (31c6eb3: + 0094 + 0087b + 0095).

## v5 trial gate PASSED (79cd6d7; 0085 + 0077 + 0094 + 0087b + 0093 + 0095; 2026-12-24 11:00-13:58 UTC)
Unit tests 263 passed. Injection recovery 0.14 (baseline 0.11). False CANDIDATEs 2 (1). Completeness SNR >= 9: 0.702 (0.441).
Known TOIs found 192 (168), kept 171 (125). Escapes: 13 null-copy CANDIDATEs, 12 at the host's own catalogued period (leaks,
0095), 1 clean (baseline 0 clean after the baseline-lookup fix): TIC 171160885 scrambled copy, P 50.42 d, SNR 38.5, on a host
whose TOI-3713.02 is a single-transit object with no catalogued period (likely that real signal; leak rule cannot match it).
Switch turned on in config for the regression gate. Pending marks stay open (listed in each record) and can revert the switch.
