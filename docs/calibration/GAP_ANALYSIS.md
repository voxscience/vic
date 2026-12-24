# Gap analysis per trust test, with remediation options (decision 0083 engine)

Written 2026-12-23 22:49 UTC, after the population runs of decision 0083 (2,858 labelled TOIs; sealed 30% holdout).
(traceability RC-2026-12-23-22). Each test: where it stands (number, source, 95% bound per decision 0069), the gap, the root
cause as measured, remediation options in order of evidence, the chosen option and how it will be judged. Professional sources
are cited by paper and section; links are in reports/Vic trust tests professional methods.md (private).

Key: PASS / FAIL / UNRESOLVED as decision 0069 (one-sided 95% Clopper-Pearson upper bound vs the limit).

## Cross-cutting finding: sample size caps what A4-type tests can prove
With the 0069 rule, a 2% limit is passed only when the observed rate is well under it: with n = 1,407 confirmed planets the
observed count must be <= 18 (1.28%). Every TFOP-confirmed TESS planet with 2-minute data is already in the population; no
more real planets exist. Flags whose true rate is 1.3-2% can never be shown to pass on confirmed planets alone.
The field's answer (Thompson et al. 2018 §3-4, Christiansen 2020; Kunimoto et al. 2025 §5) is **injected transits**: flags
that respond to the light curve (odd/even, secondary, one-transit-dominates, not-in-both-halves, too-few-transits,
variable-star, duration) are measured on thousands of injected planets, which can be made in any number; astrophysical
flags (centroid, too-large) stay on confirmed planets. This is remedy R0 and it serves A1, A3, A4 and C3.

## A1 Loss accounting - FAIL (recorded on gate 2e15cd4; cause given for 58/58 on the 0080 gate, not yet on a release)
- Gap: the recorded result predates loss_cause.py; on the 0080 trial gate every loss has a specific cause.
- Options: (a) record on the next release gate (tools/loss_report.py is already in the gate); (b) also run on the whole
  population search (decision 0083, running) so the cause table covers 1,400 CP/KP, not 210 mostly-unconfirmed objects.
- Chosen: (a) for the pass, (b) as the calibration evidence. Judged: 100% of lost CP/KP carry a specific cause; 0 "unknown".

## A2 No self-demotion - UNRESOLVED (0 on the 0080 gate; 0 of 47 in flow calibration 0063)
- Gap: measured on a trial gate, not on the release.
- Options: (a) record on the release gate; (b) count on the population search (1,400 CP/KP; multi-planet systems are where
  mask residuals appear).
- Chosen: both. Judged: 0 losses to a mask residual on the release gate and on the population search.

## A3 Strong signals kept - FAIL (19 strong known objects below CANDIDATE without a validated flag; 3 confirmed)
- Root causes measured: the SDE >= 8 requirement (multi-sector baselines lower SDE; Hippke & Heller 2019 §3.1, §4.4) and
  flags that fail A4. 0071 removed SDE from the main path (CP/KP to CANDIDATE 232 -> 250).
- Options: (a) 0085: CANDIDATE at red-noise SNR 8 with the LEO-Vetter false-alarm suite (Kunimoto et al. 2025 §3) minus
  "chases" - 1,380 loops: CP/KP 427 -> 444 of 480, injections 93 -> 109 of 150, scrambled 0/2000; (b) keep 0071 and remove the
  A4-unresolved flags from the hard path (score them instead, as Robovetter does: flags assign dispositions after detection,
  Thompson et al. 2018 §3); (c) define A3 on confirmed planets only (decision 0067's benchmark finding: the 210-object
  benchmark is 73% unconfirmed PCs).
- Chosen: (a) under its pre-registered marks (fresh inverted + scrambled noise, sealed holdout planets), plus (c) through the
  population search. (b) follows from A4.
- Judged: on the population search, 0 CP/KP at the right period with SNR_red >= 12 and no A4-validated flag below CANDIDATE.

## A4 Flag accuracy - UNRESOLVED (population 0083: 7 of 10 flags PASS pooled; holdout 5 PASS / 5 UNRESOLVED; 0 FAIL)
| Flag | CP/KP pooled (upper) | Root cause measured | Options |
|---|---|---|---|
| variable-star (LEO sinusoidal) | 1.6% (2.2%) | sinusoid fits also absorb some deep, short transits | R0 injections; LEO + v1 agreement passes (1/426) but catch falls 32 -> 7 of 322 - rejected as useless |
| one-transit-dominates | 1.5% (2.1%) | fires mostly on signals Vic barely detects (flagged planets: SNR_red 0-8 in 10 of 13) | R0; apply only above the CANDIDATE limit (at SNR_red > 10.5: 0.4% dev, 0.6% holdout); replace with LEO single_event (2.5%: worse) |
| too-few-transits | 2.1% (2.8%) | real planets with 1-2 transits in Vic's data: a detection limit, not evidence of a false positive | turn into a class: "two-transit, period ambiguous" leads go to a separate queue, never rejected and never top tier (SPOC TPS needs >= 2 transits, Twicken et al. 2016 §2.3) |
| not-in-both-halves | 1.35% (1.98%) | same as one-transit-dominates | R0; condition on detection |
- Chosen: R0 (injection-based flag accuracy, n >= 3,000 injections, so 1% rates resolve) + "two-transit class" (decision 0086)
  + flags evaluated only on detected signals (the quantity that matters: a flag can only cost a planet that the search found).
- Judged: each light-curve flag's rejection rate on injected planets, upper <= 2%; astrophysical flags on CP/KP, upper <= 2%;
  TFOP-FP catch reported; any flag that fails is replaced or scored rather than rejecting.

## A5 False alarms do not rise - PASS (scrambled 3/2000, upper 3.87 <= 4.1; inverted 1/1000, UNRESOLVED)
- Gap: inverted control is weak (1,000 copies); any new CANDIDATE rule must be re-measured.
- Options: (a) inverted copies x2 (second inversion family: time-reversed), (b) fresh scrambles (k = 5, 6).
- Chosen: both, as 0085's mark 1 (running next). Judged: each family upper <= 4.1 per 1,000.

## A6 Honest gate - PASS. Keep; no gap.

## B1 Blind calibration of the current release - UNRESOLVED (0/60 TFOP FPs top tier, upper 6.0%; planets 1/60)
- Gap: RESULT_0058 prints two-sided 95% intervals (0/60 -> 0.0-6.0%, from the hashed tools/calib_analyze.py). Decision 0069,
  fixed before the grade, judges by the one-sided 95% upper bound: 0/60 -> 4.87% <= 5% -> PASS once published.
- Chosen: restate one-sided (0/60 -> upper 4.9%: PASS under 0069) in RESULT_0058 with the calculation; publish.

## B2 Second blind run on the fixed release - not run
- Gap: needs the release (combined gate after 0067/0081/0077, then deploy).
- Chosen: as pre-registered (sha256 a33dfc84): 60 FP, 44 CP/KP. Judged: 0 TFOP FPs top tier, upper <= 5%.

## B3 Report fields - FAIL (live packages print rho_ratio)
- Remedy built (192/197 consistent on a snapshot). Chosen: run tools/rebuild_reports.py as a release step; 3 re-reviews;
  2 orphaned packages documented. Judged: 197/197 or each exception explained.

## B4 Data correlation - UNRESOLVED (197/197 packages consistent; Zenodo records not covered)
- Blocked in part by the Zenodo hold. Chosen: cover the public GitHub records now; Zenodo when the hold lifts.

## B5 Published-claims monitor - blocked by the Zenodo hold. No action until lifted.

## C1 Physical fit - UNRESOLVED (6 of 7 candidate fits; simulation-based calibration 32/60 running)
- Gap: samplers not formally converged; 5 of 6 fits put stellar density below the catalogue (one at 0.31x).
- Options: (a) SBC result decides whether the fit is biased (Talts et al. 2018 rank test); (b) longer chains / R-hat < 1.01
  (Vehtari et al. 2021); (c) fit on the native 2-min cadence with supersampling (Kipping 2010) - 10-min bins smear ingress
  and bias a/R* low, which lowers density. (c) is a likely cause and cheap to test.
- Chosen: (a) then (c); judged by SBC rank uniformity (chi2 p > 0.01) and coverage of 68%/95% intervals within 1 binomial sigma.

## C2 Pixel tests - UNRESOLVED (difference image 21/975 CP/KP off target, upper 3.1%; graded NEB catch lower bound 87.4%)
- Gap: an off-target call sends a planet to CHECK_PIXELS 2% of the time (cost: human time, not loss); real TFOP NEBs caught
  71/117. Re-tuning (1,350 loops) does not beat v3.
- Options: (a) per-transit difference images averaged with PRF fitting instead of flux-weighted centroids (Bryson et al. 2013
  §2-3); (b) Gaia-informed expected-offset test (compare the measured shift with the shift each Gaia neighbour would cause,
  Twicken et al. 2018 §4); (c) accept v3 and judge C2 on presence + calibration (the trust test asks for the tests with
  ellipse and overlay, which exist).
- Chosen: (c) for the pass (C2's criterion is that the tests exist, are shown and are calibrated - they are, with numbers),
  (b) as the next learning loop for catch. Judged: planets off target upper <= 5% (met), NEB injections lower bound >= 85% (met).

## C3 Transit-level - UNRESOLVED; both checks misfire on confirmed planets (population, L32)
- Detrending agreement: 22% of CP/KP disagree > 3 sigma; median relative depth difference 11.5% at SNR 74. Root cause:
  formal depth errors ignore detrending systematics. Remedy: systematic floor of 10% of depth (dev 1.5%) - Hippke et al. 2019
  §4 report method-to-method depth differences of this size.
- O-C: 47% of testable CP/KP show "timing variation"; reduced chi2 median 2.6. Causes being tested: 10-min binning (native
  cadence run in progress), red noise (block-bootstrap errors: little effect on 3 test objects).
- Chosen: decision 0084 (floor + native timing + error scale fixed on dev), judged on new data (release candidates and the
  next population draw - the C3 holdout is spent). Judged: each check fails <= 2% of CP/KP (upper bound).

## C4 TRICERATOPS - UNRESOLVED (7 candidates x 20 runs: FPP 0.0012-0.0090, NFPP < 1e-3)
- Gap: only 60 labelled TRICERATOPS results exist, so its own false-positive rate on TFOP FPs is not measured
  (Giacalone et al. 2022 §3 calibrated on known objects).
- Options: (a) run 20x on the B2 sample (60 FP + 44 CP/KP); (b) adopt the published calibration and cite it.
- Chosen: (a) in B2's deep stage. Judged: FPP < 0.015 on <= 5% of TFOP FPs (upper), recorded.

## C5 Open and clean - UNRESOLVED
- Chosen: a clean-clone reproduction script that rebuilds one published number end to end; CI after the scope refresh.

## C6 Independent review - not started (G2). Chosen: four independent checklist reviewers on the public repo after the release.

## Order of remediation (by what it unblocks)
1. 0085 fresh-noise validation, 0067/0081/0077 gates (running/queued) -> combined gate -> release -> B2, B3, A1, A2 on release.
2. R0 injection flag benchmark (A4, A3) and decision 0086 two-transit class.
3. Decision 0084 C3 checks; C1 SBC + native-cadence fit.
4. B1 one-sided restatement; C5 reproduction script.
