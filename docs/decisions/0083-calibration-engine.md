# 0083: calibration engine - measure once on the full labelled population, then many cross-validated loops

Date: 2026-12-23 (UTC). Status: protocol adopted before any result.
2026-12-23: calibration fidelity first; "100s of learning loops", scaled and in parallel; other activity stopped for today).

## Why
Flag calibration so far used samples of 186-296 confirmed planets. With the A4 limit of 2% and decision 0069 bounds, n ~ 190 cannot
show PASS unless almost nothing fires (0 of 186 -> upper 1.6%), so odd/even and secondary stay UNRESOLVED at 1-2%. Each loop also
re-ran the pipeline (hours). The ExoFOP TOI table holds 1,420 TFOP-confirmed planets (CP/KP), 1,344 TFOP false positives and 94 false
alarms with ephemerides: about 7x more.

## Protocol
1. Population (ops/calibration/population_0083.preregistered.json, sha256 465a4f67..d3ad): every CP/KP, FP and FA with period, epoch,
   duration (2,858). Sealed holdout = 30% by sha256(TIC) (all TOIs of a star together): 428 CP/KP, 402 FP, 28 FA. Development = 70%.
   Earlier samples overlap the population; rates are also reported excluding those objects.
2. Stage 1 (tools/feature_store.py): one measurement per object on the production-prepared light curve (release candidate code:
   0071, 0076, 0080 on), every vet statistic stored, with 0081 statistics off and on, plus LEO-Vetter.
3. Stage 2 (tools/loop_engine.py): each loop = one rule variant of one flag on one CV fold of the development part. Selection rule,
   fixed now: maximise TFOP-FP catch subject to the one-sided 95% Clopper-Pearson upper bound on CP/KP flagged <= 2% on the training
   folds; the estimate is the pooled held-out folds. Variant families are listed in loop_engine.variants() (thresholds bracketing
   the production values; production always included). Every loop is logged (loops.jsonl).
4. Holdout: read once per adopted variant (loop_engine --final FLAG=VARIANT), recorded with the 0069 verdict. A variant whose
   holdout fails is not tried again on the same holdout.
5. Adoption of any changed threshold still follows the decision-record -> trial gate -> regression gate route.
Limits: catalogue ephemerides (not Vic's own detections); TFOP dispositions are labels with their own errors (FPs include some
planets later re-dispositioned); objects without 2-minute data drop out (counted).

## First CANDIDATE-rule loops (21:14 UTC): 1,020 loops (204 variants x 5 folds) on stored search outputs

Data: 2,000 scrambled copies (A5 hosts), 480 CP/KP (0066 + 0080 draws), 150 long-duration injections, production detrending.
| Rule (full data) | Scrambled false alarms (upper /1000) | CP/KP recovered | Injections |
|---|---|---|---|
| production: pink > 10.5 & SDE >= 8, or pink > 30 | 2 / 2000 (3.15) | 410 / 480 | 83 / 150 |
| 0071 (adopted): pink > 10.5 & no LEO FA, or pink > 30 | 2 / 2000 (3.15) | 421 / 480 | 86 / 150 |
| most selected in CV: pink > 9 & SDE >= 7, or pink > 50 | 2 / 2000 (3.15) | 425 / 480 | 94 / 150 |
CV held-out estimate of "select, then apply": false alarms 5 / 2000 (upper 5.8 /1000, above the 4.1 limit -> the selection itself
is UNRESOLVED on noise), CP/KP 431 / 480, injections 94 / 150. Reading: the loops prefer a lower SNR limit (9) with SDE; the LEO
family could not be tried below 10.5 because LEO was only computed above it - a measurement gap, not evidence. Next loop: rule
bench with LEO recorded for every signal above SNR 8 (running), then the same comparison with both families on equal terms.
Nothing adopted from this.

## Difference-image (C2) loops (21:21 UTC): 1,350 loops (270 variants x 5 folds), tools/diff_loops.py

Data: 129 CP/KP + 117 TFOP NEBs (draw b), 398 sky-fixed simulated NEBs >= 1 px (draw e). Limit: planets off target upper <= 5%.
| | CP/KP off target | real NEBs caught | simulated NEBs >= 1 px |
|---|---|---|---|
| current v3 (all data) | 1 / 129 | 71 / 117 | 361 / 398 |
| CV held-out estimate of re-tuning | 4 / 129 | 80 / 117 | 369 / 398 |
Each fold picked different constants (gate 5-7, floor 1.5-2.5", min offset 7-10.5", coherence 0.3-0.7): with 129 planets the
selection is unstable and buys 9 more NEBs for 3 more wrongly flagged planets. Reading: v3 stays; the planet side needs far more
data. Next loop: difference images of all 1,420 population CP/KP (<= 4 sectors each, read-only cache), then re-run.

## A4 flag loops on the full development part (22:29 UTC): 915 loops, 981 CP/KP + 735 FP + 61 FA (306 objects without 2-min data)

| Flag | production on dev (CP/KP, upper) | CV-chosen variant | chosen on dev (CP/KP, upper) | FP catch prod -> chosen |
|---|---|---|---|---|
| odd/even | v1: 39/981 (5.2%) | rn sig>4.5 diff>0.2 | 10/981 (1.7%) | 70 -> 44 |
| secondary | v1: 55/981 (7.0%) | rn sig>4.0 LEE depth>0.1 | 13/981 (2.1%) | 168 -> 139 |
| centroid (0080) | 0/981 (0.3%) | cen>4 src>=0.3 src_sig>2 | 0/981 (0.3%) | 48 -> 88 |
| variable-star | v1: 64/981 (8.0%); LEO sinusoidal 18/981 (1.8%, upper 2.7%) | none admissible | - | 166 (v1); 72 (LEO) |
| duration-vs-star | 3/981 (0.8%) | ratio>1.75 or <0.25 | 3/981 | 86 -> 99 |
| too-large | 2/981 (0.6%) | Rp>20 | 5/981 (1.1%) | 18 -> 24 |
| one-transit-dominates | 13/981 (2.1%) | max_single>0.7 | 7/981 (1.3%) | 17 -> 8 |
| not-in-both-halves | 18/981 (2.7%) | min half SNR<2 | 11/981 (1.9%) | 33 -> 22 |
| systematic-period | 4/981 (0.9%) | production | - | 4 |
| too-few-transits | 21/981 (3.1%) | none admissible | - | 17 |
Declared before reading the holdout: two reads per flag, (a) the release-candidate rule (what A4 measures for the release:
0081 for odd/even and secondary, 0080 centroid, LEO sinusoidal for variable-star, production for the rest), (b) the CV-chosen
variant where one exists (a remediation candidate).

## Holdout read 1 (22:31 UTC): release-candidate rules on the sealed holdout (426 CP/KP, 322 FP)
PASS: secondary (0081) 3/426, centroid (0080) 0/426, too-large 3/426, not-in-both-halves 1/426, systematic-period 0/426.
UNRESOLVED: odd/even (0081) 6/426 (upper 2.8%), variable-star (LEO sinusoidal) 4/426 (2.1%), duration-vs-star 4/426 (2.1%),
one-transit-dominates 8/426 (3.4%), too-few-transits 8/426 (3.4%). None FAIL. CV-chosen variants on the holdout: no flag better
than UNRESOLVED except centroid (2/426, PASS, catch 22 -> 44) and not-in-both-halves (1/426, PASS).
Pooled dev + holdout (1,407 CP/KP; the frozen release-candidate rules were not tuned on these, except 0081 whose development
draw of 296 is inside dev): PASS for odd/even 17 (1.2%, upper 1.8%), secondary 13 (0.9%, 1.5%), centroid 0, duration 7 (0.5%),
too-large 5, not-in-both-halves 19 (1.35%, 1.98%), systematic-period 4; UNRESOLVED variable-star 22 (1.6%, 2.2%),
one-transit-dominates 21 (1.5%, 2.1%), too-few-transits 29 (2.1%, 2.8%). Any flag: CP/KP 210 -> 109 of 1,407 (v1 -> release
candidate), TFOP FP 547 -> 473 of 1,057.

## Round 2 for the three unresolved flags (1,055 loops), declared final holdout read for these three
variable-star: LEO sinusoidal & v1 z>3 amp>1.0 (dev 9/981); one-transit-dominates: max_single>0.6 & ntr>=3 (9/981);
too-few-transits: ntr<3 & SNR<15 (8/981; caveat: lets strong two-transit signals through - period ambiguity).
Holdout read 2 (22:31 UTC, final for these three): variable-star "LEO sinusoidal & v1 z>3 amp>1.0" 1/426 (upper 1.1%) PASS, but FP
catch 32 -> 7 of 322 (the flag nearly stops catching anything); one-transit-dominates "max_single>0.6 & ntr>=3" 6/426 (2.8%)
UNRESOLVED; too-few-transits "ntr<3 & SNR<15" 6/426 (2.8%) UNRESOLVED. These two holdouts are now spent for threshold
variants of these flags; further remedies must change the method (see GAP_ANALYSIS.md), judged on new data.

## C3 transit-level checks on the population (22:32 UTC): the checks themselves misfire on confirmed planets

tools/c3_pop.py on 1,384 CP/KP with 2-minute data (FPs mostly not in the target list: not measured).
| Check | CP/KP flagged as failing | Reading |
|---|---|---|
| second detrending disagrees > 3 sigma (C3 rule as written) | 303 / 1,384 (21.9%) | depth errors of deep transits are tiny, so a few-% systematic difference between detrendings fails; median |diff| of failures 11.5%, median SNR 74 |
| with a systematic floor of 5% / 10% of the depth | dev 3.8% / 1.5%; holdout 5.0% / 1.2% | a 10% floor brings it under 2% |
| O-C timing variation called (p <= 1e-3) | 411 / 871 testable (47%) | median reduced chi2 2.6, tail to 14: timing errors underestimated ~1.6x and non-Gaussian |
| ... errors x2 / x3 | dev 14.5% / 6.4% | a scale factor alone does not fix it |
Wotan depths are 2-4% shallower than Vic's at the median (6.7% for 3-6 h transits on the holdout).
Disclosure: the holdout rows were printed together with the development rows in this first look, so the C3 holdout is spent;
any C3 threshold chosen from these numbers is judged on new data (next release, B2), not on this holdout.

## C2 difference image on the population (22:43 UTC): 975 development CP/KP (holdout not read)
0077 v3 calls 21/975 confirmed planets off target (2.15%, upper 3.1%; earlier estimate 1/129 was optimistic but within the
0077 planet mark of 5%). Off target sends a lead to CHECK_PIXELS (human look), not to rejection. 0082 aperture test: 2/975 grow
(0.2%, upper 0.6%), 152 inconclusive. 1,350 re-tuning loops (270 variants x 5 folds, limit 5%): CV choice 33/975 planets
off, NEB catch 58/85 vs v3 47/85, injections 379/398 vs 361/398: buys catch with planets; v3 kept. Remedy candidates in
GAP_ANALYSIS.md.

## A2 and A3 on the population search (01:07 UTC; ~/rule-root-pop, commit 27c86dc = release candidate before 0067/0081)
1,217 CP/KP measured (203 without 2-min data); 1,149 found at the TOI period (or 1/2, 2x); 1,040 of them with SNR_red >= 12.
**A3: 89 strong confirmed planets end below CANDIDATE without an A4-validated flag (8.6%).** Causes:
| Cause | n | Remedy |
|---|---|---|
| demoted by a later "repeat-of-earlier-signal" (27 "second dip train", 4 mask residual) | 31 | decision 0087 (below) |
| v1 odd/even / secondary / variable-star flags (A4-failed versions) | 37 | 0081 + 0067 (adopted; gate pending) |
| too-few-transits / one-transit-dominates | 9 | 0086 (TWO_TRANSIT class; injection measure) |
| LEO false-alarm tests (8 sinusoidal, 4 other) | 12 | under study (sinusoidal fires on deep hot Jupiters) |
**A2: 4 confirmed planets lost to a mask residual** (TOI-2844.01, 398.01, 449.01, 1130.01; same-period repeat on the same
transits): A2 FAILS at population scale (the 210-object gate showed 0).
The 27 "second dip trains" are strong hot Jupiters (SNR_red 39-1052; e.g. TOI-157.01, 102.01, 1151.01): a dip train at phase
~0.5, or at half the period, found after masking a very deep transit. On such planets it can be the planet's own occultation
or a detrending residual of the deep transit; it is not by itself evidence of a binary. Lesson L34.

## A4 at the pipeline's own ephemeris (05:13 UTC) - the quantity the flags actually use
The feature store measured flags at the catalogue ephemeris. On drifted or single-transit ephemerides the vetting windows
miss the transit and the flags misfire (examples: TOI-849.01 measured depth 37 ppm with its real transit found as a
"secondary"; TOI-2010.01, P = 1,135 d). The population searches record the flags on the signal Vic itself found at the TOI
period - what a flag can cost in operation. Same 1,149 CP/KP found in both runs (pop: 27c86dc with v1 flags; pop3: release
candidate + 0081 + 0087):
| Flag | v1, pipeline ephemeris | RC (0081 / LEO sinusoidal) | v1 at catalogue ephemeris (earlier) | TFOP FP catch (RC, 664 found) |
|---|---|---|---|---|
| odd/even | 18 = 1.57% (upper 2.31%) | 7 = 0.61% (1.14%) PASS | 5.2% | 36 |
| secondary | 26 = 2.26% (3.13%) | 17 = 1.48% (2.21%) UNRESOLVED | 7.0% | 68 |
| variable-star | 17 = 1.48% (2.21%) | 12 = 1.04% (1.69%) PASS | 8.0% | 54 |
| too-few-transits | 13 = 1.13% (1.79%) PASS | same | 2.1% | 8 |
| one-transit-dominates | 3 = 0.26% PASS | same | 1.5% | 1 |
| centroid, not-in-both-halves, duration, too-large, systematic-period | 0-0.52% PASS | same | | |
Split: holdout (351) RC upper bounds odd/even 2.19%, secondary 2.97%, variable-star 1.78%, too-few-transits 2.59%.
Reading: the catalogue-ephemeris numbers overstated every flag's cost by 2-5x (lesson L38). At the pipeline ephemeris, with
the RC flags, every flag passes on the pooled set except secondary (UNRESOLVED); 0081 itself failed its trial gate, so the
odd/even and secondary rows for the release are the v1 rows (UNRESOLVED). Both measurements are reported; the pipeline
ephemeris is the A4 quantity from here on (decision 0060: "a flag rejecting > 2% of known planets").
