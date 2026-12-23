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
| B2 Blind calibration, fixed release | Second pre-registered run (new sample, drawn by the same rules, excluding the first 120): 0 TFOP false positives graded top tier (K1 excluded), reported with its 95% interval and with the planet pass rate. |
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
