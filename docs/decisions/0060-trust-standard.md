# 0060: Trust standard. Production and publishing stay frozen until every test below passes

Date: 2026-12-23. Status: adopted.
Freeze: `state/FREEZE` (hunt, review, deep, feed paused; no Zenodo drafts or GOLD dossiers). Testing continues.

"100%" means: every test passes its criterion below, every loss has a stated cause, and nothing public depends on an
unmeasured check. It does not mean finding every planet that exists; completeness is measured and published instead.

## A. The search keeps what it finds (gates resumption of the hunt)
| Test | Criterion |
|---|---|
| A1 Loss accounting | Every known benchmark planet not kept as CANDIDATE has an automatic, specific cause (no "below SNR/SDE" without the numbers and the rule that applied). 100% accounted. |
| A2 No self-demotion | 0 known planets lost because a residual of the same transit was found again after masking. |
| A3 Strong signals kept | 0 known planets found at the right period with red-noise SNR >= 12 and no flag that is itself validated (A4) that end below CANDIDATE. |
| A4 Flag accuracy | Each vetting flag is measured on known planets and on known false positives (benchmark + TFOP FP list, not the calibration sample). A flag that rejects more than 2% of known planets is fixed or replaced. |
| A5 False alarms do not rise | Scrambled and inverted copies: CANDIDATE rate not above the 2e15cd4 baseline (4.1 per 1,000 scrambled, 0 per 100 inverted), at the 95% level. |
| A6 Honest gate | A gate fails if more than 5% of its reviews ran without an answer from a required service (Gaia). No degraded passes. |

## B. Grades mean what they say (gates resumption of review, deep checks and grading)
| Test | Criterion |
|---|---|
| B1 Blind calibration, current release | Run to completion as pre-registered (calibration/PROTOCOL.md) and published whatever it shows. |
| B2 Blind calibration, fixed release | As amended by 0112: B2b, a pre-registered temporal-holdout sample of >= 124 TFOP false positives, vetting-only at the TFOP ephemeris certifies; one-sided 95% Clopper-Pearson upper bound on the top-tier FP rate <= 5% with unmeasured FPs counted as top tier (PASS), > 5% from top-tier FPs alone (FAIL), else UNRESOLVED; planet recall at or above the pre-registered minimum; end to end reported. |
| B3 Report fields | An automated test asserts that every number printed in reports, vetting sheets and records is the same quantity the deciding check used (0059 class of error: 0 cases). |
| B4 Data correlation | Scorecard, package, vetting sheet, candidate list and public record of each candidate refer to the same signal: same signal id, period within 1e-4 relative, depth within 1 sigma. 100% consistent. |
| B5 Published-claims monitor | Every public record is re-checked against the current standard on every rescore; any disagreement is an alert on the dashboard and in the activity log. |

## C. Publishable means checkable (gates any new public candidate)
| Test | Criterion |
|---|---|
| C1 Physical transit fit | Limb-darkened fit with impact parameter, grazing test (b + Rp/R* < 1) and transit-implied stellar density with uncertainties. |
| C2 Pixel tests | Difference image with Gaia DR3 overlay and centroid error ellipse; aperture-size depth test. |
| C3 Transit-level tests | Every individual transit shown; second, independent detrending recovers the signal; O-C diagram. |
| C4 TRICERATOPS | At least 20 runs, mean and spread reported; FPP < 0.015 and NFPP < 1e-3 to be called statistically validated, otherwise "candidate". |
| C5 Open and clean | All files public; scrub_package passes; numbers reproducible from the public files by a script in the repository. |
| C6 Independent review | Before any public candidate: review by a person outside the project, or at minimum a separate reviewer that sees only the public files. |

The freeze lifts in stages: A complete -> hunt resumes; B complete -> review, deep and grades resume; C complete for a
candidate -> that candidate may be published.

## Amendment 2026-12-23 (decision 0069)
Rate pass marks (A4, A5, B2) are judged by 95% bounds: PASS, FAIL or UNRESOLVED. B2's zero-count target is restated as a top-tier false-positive rate with 95% upper bound <= 5% from at least 59 TFOP false positives. See 0069.

## Provenance (added 2026-12-24; the original record gave none, which broke the rule that every threshold states its source)
| Test | Where it came from | Threshold source |
|---|---|---|
| A1, A2, A3 | Failures found in the project's own benchmark on 2026-12-22: losses recorded only as "below SNR/SDE"; planets demoted by their own masking residual; strong known planets ending below CANDIDATE | A3's SNR_red >= 12: project choice (no published source), well above the search threshold |
| A4 | v1 vetting flags (odd/even > 4 sigma and > 20%, from 140ec0e) had no source or record; practice: Kepler DR25 Robovetter measures each metric on known planets and FPs (Thompson et al. 2018 §4-5; Coughlin et al. 2017) | 2%: project choice, not published |
| A5 | Kepler DR25 reliability from inverted and scrambled light curves (Thompson et al. 2018 §3; Coughlin et al. 2017) | Baseline 4.1/1000 = Vic's own release 2e15cd4 |
| A6 | Gates had passed with Gaia look-ups failing silently | 5%: project choice |
| B1, B2 | The GOLD over-claim before any calibration (project lessons); blind pre-registered calibration as in clinical and survey practice | B2 bound <= 5% from >= 59 FPs: decision 0069 (one-sided 95% Clopper-Pearson) |
| B3 | Reports printed a density ratio that the deciding check did not use (decision 0059) | 0 cases |
| B4 | Same failure class as B3, across records | period 1e-4, depth 1 sigma: project choice |
| C1 | Outside critique R2.A1-A3 (docs/REVIEW_TRACEABILITY.md) | coverage marks: decision 0079 |
| C2 | Outside critique R1.8, R2.B1-B2 | decisions 0077, 0082 |
| C3 | Outside critique R2.C1, R2.C3, R2.E5 | decision 0084 |
| C4 | Outside critique R1.4, R2.C4 | FPP < 0.015 and NFPP < 1e-3: Giacalone et al. 2021 (validation thresholds) |
| C5 | Outside critique R1.2, R1.3, R1.6, R2.D1-D2 | - |
| B5, C6 | Project design; deferred by decision 0090 | - |
Project-choice thresholds (A3 12, A4 2%, A6 5%, B4 tolerances) are open to challenge; changing one needs a decision record.

## Amendment 2026-12-24 (decision 0091)
A4 is judged on total planet loss across all flags (upper bound <= 5%, target 2%); per-flag rates reported, a flag above 2% is reviewed. To be revisited.

## Amendment 2026-12-24 (decision 0092)
New scored test D1 (injection completeness of the hunt); gates resumption of the hunt with A1-A6. Trust standard: 16 tests.
