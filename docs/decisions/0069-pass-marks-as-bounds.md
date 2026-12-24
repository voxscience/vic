# 0069: trust-standard pass marks judged by 95% bounds; B2 target restated as a bounded rate (amends 0060)

Date: 2026-12-23. Status: adopted.
the two questions raised by the professional-methods research: point estimate or 95% bound; keep B2's zero-FP target or not).
Fixed before any B1/B2 grade exists (0058 deep stage still running; no label seen) and before any new A4/A5 measurement.

## Why
A pass mark that a finite sample cannot resolve is not evidence. Survey papers state a rate with its interval and claim a limit
only when the interval supports it (Kepler DR25 reliability with uncertainties, Thompson et al. 2018 sec. 7; LEO-Vetter
completeness and reliability, Kunimoto et al. 2025 sec. 6; statistical validation thresholds quoted as limits, Giacalone et al.
2021). A zero-count target cannot be shown with any finite sample; what can be shown is an upper bound. No published TESS vetter
reaches zero: LEO-Vetter passed 2 of 12 detected TFOP false positives (both nearby eclipsing binaries).

## Rule (applies to every rate pass mark: A3 counts stay counts; A4, A5, B2 and any later rate mark)
- Every rate is reported with its 95% interval: Wilson for proportions (Brown, Cai & DasGupta 2001), exact one-sided
  Clopper-Pearson for "k of n" upper limits.
- Three outcomes. **PASS**: the 95% upper bound is at or below the limit. **FAIL**: the 95% lower bound is above the limit.
  **UNRESOLVED**: otherwise. UNRESOLVED never counts as a pass; the remedy is a larger pre-registered sample, never a new limit.
- The sample size is fixed in the pre-registration so that PASS is attainable. Examples (computed): A4 at 2% needs, for PASS,
  at most 1 flagged of 296, 5 of 600, 11 of 1,000 confirmed planets; B2 at 5% needs 0 of 59-92, at most 1 of 93-123.

## Restated marks
- **A4**: each flag's rate on confirmed planets (CP/KP only) PASS at 2% by the rule; measured on a locked set of confirmed
  planets with 2-minute data that excludes the development (0066) and validation (0067) draws; catch rate on TFOP false
  positives reported with interval. A flag that FAILs is fixed or replaced (as before).
- **A5**: scrambled and inverted copies reported separately, per copy and per detection. Limit unchanged (4.1 per 1,000 scrambled,
  the 2e15cd4 baseline), judged by the rule; this needs at least 730 copies with no false CANDIDATE, so the gate's ~100 copies
  per type can only show FAIL or UNRESOLVED. Inverted copies are kept but reported as a separate, weaker control (LEO-Vetter
  dropped inversion for TESS because scattered light is not symmetric in time).
- **B1**: unchanged: run as pre-registered and published whatever it shows; the rate and interval are reported by this rule.
- **B2**: "0 TFOP false positives graded top tier" becomes: top-tier false-positive rate, 95% upper bound <= 5%, from at least
  59 TFOP false positives in the blind sample; every false positive that reaches the top tier is named with its failure mode
  (as LEO-Vetter reports its 2). With B2's planned 60 false positives this is the same outcome as before (0 passes, 1 fails),
  so nothing is loosened.
- Language: a candidate that passes all of this is still "passes Vic's screening; not validated", with the measured rate quoted.

## Not changed
Limits themselves (2%, 4.1 per 1,000, 5%) and every other test. Earlier recorded results stand: A4 FAIL (variable-star lower
bound 3.1% > 2%).
