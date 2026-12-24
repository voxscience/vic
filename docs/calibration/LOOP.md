# Calibration loop register

Rule: every trust test and every check is calibrated. For each result: deep cited research on the gap -> assessment (root cause,
checked against the code) -> remediation (decision record) -> test for improvement (development set, trial gate, independent
validation, pre-registered) -> new result -> research again. Outcomes use decision 0069 (PASS / FAIL / UNRESOLVED on 95% bounds).
Improvement per test is measured: every result is appended to docs/calibration/loop_metrics.jsonl and
tools/loop_report.py writes docs/calibration/LOOP_IMPROVEMENT.md (history per metric, 95% intervals, verdict). Research reports are private (reports/); sources are cited in each decision record. Newest iteration first in each row.

| Test | How it is calibrated (set, n) | Current result | Gap / root cause (assessed) | Research | Remediation | Improvement test | Iter. |
|---|---|---|---|---|---|---|---|
| A1 Loss accounting | gate benchmark | 61/61 losses have a cause; not recorded by a gate | needs a real gate on v4-report; benchmark 73% PC (I20) | R1 (calibration design) | loss_cause + gate record | next real gate | 1 |
| A2 No self-demotion | gate benchmark + flow F3b | 0 (3 repeats are second dips); F3b 0/47 | repeat rule broader than Kepler/EDI (period match only, no epoch test) | R1 (vetting flags) | planned: epoch-coincidence rule (Robovetter/EDI) | trial gate | 1 |
| A3 Strong signals kept | gate benchmark + flow F2 | FAIL 19 (3 CP); flow F2 FAIL 4/27 | SDE gate; odd/even, secondary flags; red noise | R1 | 0070 detrending (in trial), 0071 FA suite for SDE, 0067 flags | trial gates | 1 |
| A4 Flag accuracy | 0066 dev (296 CP/KP, 228 FP); 0067 validation draw | FAIL: variable-star 5.1% (3.1-8.2), secondary 3.0%, odd/even 2.7% | white-noise errors, no trials correction, 15%-depth rule; 1-day median leaves red noise (F_red) | R1; L16 | 0070 detrending first, then 0067 replacements (LEO odd/even better on dev) | 0070 dev run (paired), validation draw | 1 |
| A4 / 0070 detrending (iteration 3) | 0066 dev, paired off/on | flags on CP/KP 33 -> 29 (0 new); on FPs 108 -> 108; F_red>1.8 on CP/KP 71 -> 25 | 1-day median leaves red noise; biweight branch had 2 defects (L24) | Hippke 2019 window rule; long transits at risk | defects fixed; long-duration injection pass mark | longdur run + gate rerun, then 0067 validation draw |
| A5 False alarms | gate scrambled/inverted (~100 each); flow F5 150+150 | baseline 4.1/1000; flow 0/150 both | sample too small to PASS by 0069 (needs >= 730 copies at 0) | R1 | planned: >= 2,000 scrambled copies, scrambled and inverted separate | dedicated run | 1 |
| A6 Honest gate | gate | PASS | - | - | - | every gate | - |
| B1 Blind calibration (release) | 0058: 60 CP-like + 60 TFOP FP, pre-registered | running (deep 22/76) | - | R1: 60 FPs give a 4.9% bound at 0 | - | result -> RESULT_0058.md | 1 |
| B2 Blind calibration (fixed release) | new draw after fixes | not started | restated by 0069 (<= 5% bound, >= 59 FPs) | R1 | 0069 | after architecture fixes pass | 0 |
| B3 Report fields | 197 stored packages | FAIL (195 print rho_ratio) | packages built before 0059; not rebuilt | R1 (assurance) | rebuild at next release; render-from-record test planned | correlate.py B3 | 1 |
| B4 Data correlation | 197 packages x 7 record types | 197/197 consistent; public records not covered (Zenodo hold) | - | R1 | - | correlate.py B4 | 1 |
| B5 Claims monitor | public records | blocked (Zenodo hold) | - | R1: snapshot + rescore diff + issue | planned | - | 0 |
| C1 Physical fit | synthetic injections (tests) + TOI-3364.01 | converges with DE moves; case 2 median b low in 4/4 seeds | ASSESSED: profile likelihood flat in b over 0-0.6 (dchi2 < 2), steep above 0.7: b not identifiable at 10-min cadence; prior volume pulls median low; density follows (1-b^2)^1.5 (Carter 2008) | R2 done (transit_fit_degeneracy.md) | b reported as upper limit when not constrained, density as range; tests judge 95% coverage; next: native 2-min fit, (ln r, b, ln T14) basis, simulation-based calibration (Talts 2018) for the C1 pass mark | tests running; 2-min study running; SBC planned | 3 |
| C2 Pixel tests | - | partial (difference image) | no centroid error ellipse, no aperture-depth test | R1: 3 sigma + floor; aperture depth (QLP/TFSS) | planned | known NEB TOIs | 0 |
| C3 Transit-level | synthetic periodic/TTV (tests); 7 candidates | second detrender agrees on 7/7 (0.2-1.8 sigma); O-C was false-alarming at per-transit SNR ~3 | timings non-Gaussian at low SNR | measured (L18); R2 done (timing_and_detrending.md): Holczer 2016 SNR tiers, per-transit F-test, MAD scatter, shuffle p-values, p <= 1e-4; Ofir 2018 joint TTV fit for low SNR | SNR >= 10 cut, untested below (9d54735); next: F-test + MAD + shuffle p-values, per-star injection calibration; joint TTV fit with red-noise-preserving null for the 7 leads | rerun on 7: detrender agrees 7/7; O-C untested 7/7 (no transit with per-transit SNR >= 10) | 2 |
| C4 TRICERATOPS | 7 candidates x 20 runs | all meet FPP < 0.015, NFPP < 1e-3 | TRICERATOPS itself uncalibrated; prior dependence (12 -> 2 validations) | R1 | 0062 TRI test; alternative-prior column planned | 0062 | 1 |
| C5 Open, reproducible | public repo | partial (no regeneration script) | - | R1 (FAIR4RS, SLSA L1) | planned manifest + script | outside rerun | 0 |
| C6 Independent review | - | open | no standard accepts an AI reviewer alone | R1 | blinded reviewer agent + outside human sign-off | agreement on calibration set | 0 |
| Flow F4 binaries | flow 0063: 150 per binary type | FAIL as a stress test: eb_secondary 28/148, eb_oddeven 3/148 at SHORTLIST; not a population rate (L20) | (1) secondary flag needs > 15% of primary depth, no significance-based test, no occultation exemption; (2) no V-shape or SWEET test; (3) simulated population not physical (depth ratio independent of companion size) | R2 done (shallow_secondary_binaries.md) | 0067: LEO MS4-MS6 + occultation exemption; add V-shape (LEO V >= 1.5) and SWEET; simfp v2 physical population (W1.6) | flow rerun per scenario; real TESS EB catalogue (Prsa 2022) catch rate | 2 |

R1 = reports/Vic trust tests professional methods.md (2026-12-23). R2 = second research round (C1 cadence/degeneracy, low-SNR timing,
shallow-secondary binaries), started 2026-12-23.

| 2026-12-23 19:30 | A4 centroid / 0076 | Per-transit centroid shifts: dev CP/KP 3->5 (p=0.36), FP catch 7->31, flux-only injections 9->0 | Validation on 0067 draw running |
| 2026-12-23 19:30 | A3/A5 / 0071 | LEO FA suite instead of SDE (dev, biweight): null 4->2 per 2000, CP/KP 245->254, injections 89->95 | Re-measure on production detrending + trial gate running |
| 2026-12-23 19:30 | A4 / 0070 | Validation: planets 43->37 flagged, but FP catch 118->111 (1b FAIL) | Not adopted; next: biweight for search only, flags on production LC |
| 2026-12-23 19:30 | C2 / 0077 | Difference image pooled sector medians (bug); per-transit fix clears 4/4 demoted planets | Floor + 3-outcome rule needs SG1 NEB catch sample |
