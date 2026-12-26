# Outside review: traceability matrix

Every point raised in three outside inputs, with what Vic does about it, its status and the evidence. Status is checked against
the code and data, not memory. Updated at every milestone with the systems engineering document.

Status words: **DONE** (in place, evidence named) - **PARTIAL** (part in place; the missing part named) - **OPEN** (not started)
- **DEFERRED** (deliberately postponed, reason given).

Sources: R1 = third-party critique of Zenodo record 25472008; R2 = the "Wow / OMG" vetting standard; R3 = the dashboard
specification. Revision 2, 2026-12-23.

## R1: critique of Zenodo record 25472008

| # | Point | Status | What Vic does / evidence | Next step |
|---|---|---|---|---|
| R1.1 | Submit as community TOI on ExoFOP, not standalone Zenodo | DEFERRED | Operator decision: no ExoFOP posting until the trust standard (0060) passes stage C | revisit at stage C |
| R1.2 | Files restricted; 0 bytes accessible | PARTIAL | Correction for 25472008 built with open files; rule: Zenodo files always open | the other published records still have restricted files: post open correction versions (waits on Zenodo token) |
| R1.3 | No plots, light curves, stellar inputs or code | PARTIAL | Vetting sheets (8), code public on GitHub (MIT) | light-curve files (CSV/FITS) per candidate in the public folder |
| R1.4 | TRICERATOPS with 5 runs is fragile; no contrast curves | PARTIAL | 20-run reruns done for all 7 (FPP 0.0012-0.0090, NFPP < 1e-3 each; activity log); contrast curves used where ExoFOP has them (TIC 306990399) | show mean and spread on the vetting sheets; fetch contrast curves for every candidate automatically; TRICERATOPS itself calibrated by 0062 TRI |
| R1.5 | Conventions (BJD_TDB, ExoFOP units, odd/even, FAP) | DONE | Met per the reviewer | - |
| R1.6 | AI disclosure good, but pipeline closed-source | DONE | Repository public, MIT; disclosure kept | CI live after next gated export |
| R1.7 | 2.9 sigma secondary eclipse is an EB signature | DONE | S5 phase-0.5 false-alarm test required (0053); 275509464 withdrawn; sheet plots phase 0.5 | flow calibration measures the secondary check's catch rate (0063) |
| R1.8 | Crowded field; difference image not published; no Gaia overlay | PARTIAL | Sheets show the difference image with Gaia DR3 sources from the image WCS | centroid with 1 and 3 sigma error ellipses (R2.B1) |
| R1.9 | Missing Tmag, Teff, log g, RUWE, impact parameter, U vs V shape | PARTIAL | Sheet section 4 has Tmag, Teff, R*, log g, M*, RUWE, contamination, flat fraction | impact parameter needs the physical fit (R2.A1) |
| R1.10 | Ground follow-up: 0.5 mmag too shallow; needs target/neighbour chart | DONE | Sheet: difference/direct image with numbered Gaia sources; NEB table with source, separation, position angle, G, delta-G, depth needed | - |
| R1.11 | Injection-recovery benchmark so the math can be trusted | PARTIAL | Gate injections (search stage); blind calibration 0058 running; suite 0062 pre-registered; flow calibration 0063 built | publish all results |

## R2: the "Wow / OMG" standard

| # | Point | Status | What Vic does / evidence | Next step |
|---|---|---|---|---|
| R2.A1 | Limb-darkened MCMC transit fit (juliet / exoplanet / batman + emcee), not a box | OPEN | Review fits a trapezoid by least squares | batman + emcee fit for every candidate; chains published (trust standard C1) |
| R2.A2 | Impact parameter and grazing test (b + Rp/R* < 1) | PARTIAL | V-shape rule (flat fraction < 0.1 and k > 0.12); b not trusted from the trapezoid | from the MCMC fit; flow calibration measures the V-shape rule on simulated grazing binaries |
| R2.A3 | Stellar density from the transit vs catalogue | PARTIAL | b = 0 upper bound only (0059) | full posterior from MCMC |
| R2.B1 | Difference image + PRF centroid with 1 and 3 sigma ellipses; Gaia sources to delta-T < 8 | PARTIAL | WCS difference image with Gaia overlay; centroid offset in sigma in deep checks | plot ellipses; extend overlay to delta-T < 8 |
| R2.B2 | Depth constant across small, nominal and large apertures | OPEN | Only per-sector depth consistency (p > 1e-6) | aperture-size depth test from TESScut / TPF pixels |
| R2.B3 | Gaia RUWE, astrometric excess noise, contamination | DONE | RUWE <= 1.4 required (S6, 0055); sheet prints RUWE, astrometric excess noise and its significance, TIC contamination | - |
| R2.C1 | Individual-transit gallery with momentum dumps and scattered light marked | OPEN | Glitch map measured; per-transit plot only in ttv_check for one star | gallery page on every sheet (trust standard C3) |
| R2.C2 | No secondary (< 2 sigma) and no ellipsoidal variation | PARTIAL | Secondary: S5 + sheet; ellipsoidal: only the general variable-star flag | explicit fit of ellipsoidal and reflection terms at P and P/2 |
| R2.C3 | Survives two independent detrenders (PDCSAP vs SAP/FFI with Wotan biweight or GP) | PARTIAL | SAP vs PDCSAP (S3); 2-min vs FFI (D3) | second detrender (Wotan biweight) as a required check |
| R2.C4 | TRICERATOPS >= 20 runs, FPP < 0.015 and NFPP < 1e-3, with contrast curves | PARTIAL | See R1.4 | see R1.4 |
| R2.D1 | Downloadable light curves, chains, vetting PDFs | PARTIAL | Vetting PDFs public | light curves now; chains after R2.A1 |
| R2.D2 | Public pipeline with injection-recovery or recovery of known TOIs | PARTIAL | Public; gate recovers 210 known TOIs (numbers in README) | publish calibration results (0058, 0062, 0063) |
| R2.E1 | Bright, quiet host (Tmag < 10.5) for RV | DONE (measured) | Science-value table: Tmag, RUWE, predicted K | show on sheets, dashboard, public (see SV below) |
| R2.E2 | TSM / ESM (Kempton et al. 2018) | DONE (measured) | Science-value table | as above |
| R2.E3 | Under-sampled regimes: long period, radius valley, hot-Neptune desert | DONE (measured) | Science-value table flags each | as above |
| R2.E4 | Additional planets in known TOI systems; near resonance | DONE (measured) | Flags TOI-system membership and period ratios (e.g. TIC 306990399 near 3:2) | - |
| R2.E5 | O-C diagram showing TTVs | PARTIAL | tools/ttv_check.py, one star | O-C for every multi-transit candidate on its sheet |
| R2.F1 | Follow-up block: predicted RV semi-amplitude K | DONE | Sheet follow-up line (Chen & Kipping 2017), labelled conditional on the signal being a planet | - |
| R2.F2 | Follow-up block: TSM / ESM | DONE | Sheet follow-up line (Kempton et al. 2018), Teq and regimes | - |
| R2.F3 | NEB clearing table: Gaia ID, separation, position angle, delta-Tmag, depth needed | DONE | ID, separation, position angle, G, delta-G, depth needed; delta-G stands in for delta-Tmag (within ~0.3 mag for most stars) | - |
| R2.G | Tier benchmark Competent / Wow / OMG | OPEN | - | score every candidate against this checklist and print which items are met |

## SV: "I want us to also measure in scientific value"

| # | Point | Status | What Vic does / evidence | Next step |
|---|---|---|---|---|
| SV1 | Measure each candidate's scientific value | PARTIAL | ops/report/science_value.py: K, Tmag, RUWE, TSM, ESM, Teq, regimes, resonance; 14 objects | run on every SHORTLIST, not only GOLD-era |
| SV2 | Make it visible | OPEN | Not on dashboard, sheets or GitHub | add to all three |
| SV3 | Value must be weighted by how likely the signal is real | OPEN | - | report value x calibrated reliability (from 0058 / 0062) once calibration exists; until then labelled conditional |
| SV4 | Track over time | OPEN | - | dashboard history of high-value candidates |
| SV5 | Radii feed the metrics; depths are biased low (I13) | OPEN | Found by calibration | correct or quote the bias before any value is published |

## R3: dashboard specification

| # | Point | Status | Evidence |
|---|---|---|---|
| R3.1-7 | Hero, tier tiles, goals, history charts, gallery with countdowns and badges, pipeline health, activity log | DONE | vic/ops/dashboard.py; goals changed to the trust standard by 0061; freeze banner |
| R3.8 | Read-only, local only, through a release | DONE | Served by the live web worker; no outbound actions |


| # | Request | Status | Evidence | Next step |
|---|---|---|---|---|
| RC1 | "Focus on running calibration tests and earning trust" (2026-12-23) | PARTIAL | 0058 review stage running; flow calibration 0063 recorded and running (150 hosts); report judges F1-F5 | 0058 deep + analysis (B1); 0062 EB/FA; flow report |
| RC3 | "Keep calibrating and improving; do not stop until we hit our goals; if tests fail, fix and run them again" (2026-12-23) | PARTIAL | Standing; 2 of 17 trust tests pass. Loop: measure -> root cause -> decision record -> trial gate -> adopt or withdraw (0064 in trial, 0065 withdrawn) | finish 0064 trial; 0066 flag accuracy (A4); confirmed-planet set for A1-A3 (0067) |
| RC4 | "Take it apart piece by piece, no bandaids, nothing is sacred; replace with a researched approach if needed" (2026-12-23) | PARTIAL | Benchmark itself questioned: 73% unconfirmed PC, so A1-A4 are re-founded on TFOP CP/KP + FP (0066). Detrending replaced in trial (0064, Breger 1993 / Kepler TPS precedent). Unsourced odd/even threshold to be re-derived from 0066 data (I16) | 0066 report; per-flag thresholds from data via decision records |
| RC5 | "Research each test 1 by 1 with deep cited research (solved problems, emulate them); check we process tests in the right order to find GOLD candidates" (2026-12-23) | PARTIAL | Report done 06:20 UTC (private: reports/Vic trust tests professional methods.md): one architectural error (astrophysical flags as hard rejects in the search loop); 8 ranked changes | report in reports/; then a decision record per adopted method, each through trial and regression gates |
| RC6 | "Every result researched deeply, assessed, remediated, tested for improvement, then the loop again ... for every test we must calibrate" (2026-12-23) | PARTIAL | Standing rule (memory). docs/calibration/LOOP.md: one row per test with calibration set, result, root cause, research, remediation, improvement test, iteration | keep every row moving; second research round started |
| RC7 | "Make sure documentation is up to date and we follow a global master manifest and project plan" | Done: docs/PROJECT_PLAN.md is the manifest; doc_check.py verifies records, index and mirrors | Keep current at every result |
| RC8 | Pasted CPU-budget plan (pin maths threads, per-job budget, admission rule, measure before/after) | Done: ops/cpu_budget.sh, gate-trial.sh; benchmark 260 -> ~1,250 objects/h, CPU pressure 21-34% -> 8-14% | Running 0058/0062 chains were not changed while running |
| RC9 | "Continue measurings and management of the learning loops - measure learning improvement / test" | Done: loop_metrics.jsonl + tools/loop_report.py -> LOOP_IMPROVEMENT.md (Wilson intervals, verdicts) | Add a row at every result |
| RC10 | "Fix the 14 deep failures first" | Done: 12 deep decisions + 2 MAST hangs; K2 bug fixed; MAST hang fixed (direct TESScut); difference-image bug fixed (4 planet demotions); decisions 0075, 0077 proposed | Judge 0075/0077 on fresh samples (B2) |

## Summary (revision 2)

| Source | Points | DONE | PARTIAL | OPEN | DEFERRED |
|---|---|---|---|---|---|
| R1 | 11 | 4 | 6 | 0 | 1 |
| R2 | 21 | 8 | 9 | 4 | 0 |
| SV | 5 | 0 | 1 | 4 | 0 |
| R3 | 2 | 2 | 0 | 0 | 0 |
| RC-2026-12-23-21 | R Carter: agrees with the order (gates -> combined gate -> deploy -> B3 rebuild -> B2); wants the same full trust/calibration status report after testing on the new release | Accepted | Deliver the 17-test table re-measured on the release after B2 |
| RC-2026-12-23-22 | R Carter: after every trust test has been run thoroughly through the calibration engine (1,000+ checks), deliver a deep analysis per test with several remediation options for each remaining gap to complete calibration; new versions may be run as part of this | Accepted | Engine runs on A1-A5, C1-C3 (others: deterministic or blocked, stated); then the gap analysis document (docs/calibration/GAP_ANALYSIS.md) |
| RC-2026-12-24-01 | R Carter 2026-12-24 | B2: run now labelled partially unblinded; fully blind repeat later (after L39 leak) | Accepted | B2 on the release; B2b drawn from post-2026-12-23 TFOP FPs (>= 59) |
| RC-2026-12-24-02 | R Carter 2026-12-24 | Remove C6, B5 'etc'; focus on tests we care about | Done (0090): B5, C6 deferred; C5 kept (core to outside verification) - R Carter to say if 'etc' includes more | 15 scored tests |
| RC-2026-12-24-03 | R Carter 2026-12-24 | Deep research: is the trust standard a complete gauntlet; can we do more | In progress | 4 research strands + report reports/Vic trust test completeness.md |
| RC-2026-12-24-04 | R Carter 2026-12-24 | Find a published or data-derived basis for the four unsourced thresholds (A3 SNR 12, A4 2%, A6 5%, B4 tolerances) | In progress | research strand threshold_basis; any change by decision record + gate |
| RC-2026-12-24-05 | R Carter 2026-12-24 | Move A4 to total loss across all flags for now; note to revisit | Done (0091); first measure 6.88% FAIL | REVISIT after completeness report and flag re-tune: bound, per-SNR target, shared loss budget with A2/A3 |
| RC-2026-12-24-06 | R Carter 2026-12-24 | Add D1 injection completeness | Done (0092): pre-registered, running on the second machine | report and grade |
| RC-2026-12-24-07 | R Carter 2026-12-24 | Deep-research A2, A3 and C1 so they can be remediated completely before v5 | Research done (reports/Vic A2 A3 C1 remediation.md, private); A2 root cause confirmed (median trend fitted with transits in: decision 0097, population run running); C1 four-ensemble rank-normalised R-hat implemented (0098 draft, smoke test running); A3 options need R Carter (2-transit policy vs LEO N>=3; zero-loss mark) | 0097 population marks; 0098 fresh SBC draw; A3 decision |
| RC-2026-12-24-08 | R Carter 2026-12-24 ~19:40: approved the B3 live step; "lets get 16 on 16 next" | B3 live step done (192 re-rendered, orphan s316914 retired, GOLD TIC 230227930 regenerated from signal 335897, superseded s323233 retired); B1 PASS (public push cabb8f0); C2 FFI pixel tests on sheets (5561ba9); C4 decision 0101; C3 held-out grade pre-registered on D1 injections (0084 am.
| RC-2026-12-24-09 | R Carter 2026-12-24: "retire the 47 duplicates ... lets release now ... the loop is test, analyse and deepresearch, remediate, test ... hit 16/16"; "keep going - do what you can in parallel dont stop until we hit 16/16" | 47 duplicates retired (B4 148/148 on snapshot); v5.1 (8e1f923) suite 267 passed, regression gate running; sheets rebuilt with FFI positions (C2); 0101 (C4), 0102 (A4 incl. LEO gate, proposed), 0103 (C1 v4, proposed, fresh draw running); pop97/pop100 for A2/A3 running | Partial: after deploy, live report rebuild (needs approval), gated export, record B3/B4/C2/C4/C5; grade 0097/0100/0103; D1 repeat on RC |
| RC-2026-12-24-10 | R Carter 2026-12-24 ~20:25: "yes use 0105 and report both - keep going in parallel" | 0105 adopted (0092 amendment 1); completeness.py reports D1a, D1b, end-to-end and the 0092 number; dev D1b 90.8% (lower 89.2%) | Graded on the release-candidate D1 run (local shards 0-5 + second machine 6-9) |
| RC-2026-12-24-11 | R Carter 2026-12-24 ~22:05: "are we causing our own problems? is there a sequencing problem? is there a reason for A3 and A4 to have this leo relationship?" | Answered: yes, a sequencing/accounting gap (L55): LEO gate (0085) added after A3/A4 (0060) without re-deriving their accounting. No intrinsic A3-A4 trade; the real trade is the LEO gate's planet cost vs its catches. | Next: 0107 per-test LEO gate on pop100 development data, holdout once, A5 rerun, then v5.2 gate; D1 recomputed offline from recorded LEO tests |
| RC-2026-12-24-12 | R Carter 2026-12-24 ~22:40: "one combined gate - keep going in parallel" (v5.2: switches on in the release candidate's config, one gate run serves as trial and regression gate, deploy only on pass) | Accepted; ~/m3/release_v52.sh armed (waits for the graded switch set in ~/m3/v52_switches) | Grade 0097b, 0100, 0104 (470-key subset), 0107 holdout; write the passing set; gate; A5 on v5.2 in parallel |
| RC-2026-12-24-13 | R Carter 23:20 UTC: prepare a full review of all candidates and a hunt restart after the next gate; "do what it takes to have everything scanned and up to date with new standard (v5.2)"; keep the freeze until then; iterate, v5.2 as close as we can get, not perfect | Accepted | 0109 supersede rule (in v5.2 gate, 9f83bf7); tools/resweep.py dry run (572 review-stage stars, armed); staged full update of 3,064 candidate stars (~/m3/stage52_prep.sh, after v5.2 deploy); remaining 977k searched stars re-searched by the restarted hunt (agreed 23:28) | Staged report -> R Carter approves the live apply and lifts the freeze |
| RC-2026-12-25-01 | R Carter 04:40 UTC: "lets dig into B2 - this is critical - we cant have a flakey system and our measurement testing methodology is garbage - this is a solved problem - perform deep-research and optimize" | PARTIAL: research done (reports/Vic B2 measurement robustness.md, 4 strands). Item 1 (TRICERATOPS background-population defect, L61) fixed in tools/fpp.py 3a48b2c and inside v5.2 RC try 3 (gate running). Run 1 shown uninformative (34/60 FPs left at search; one-sided bound needs 0/59).
