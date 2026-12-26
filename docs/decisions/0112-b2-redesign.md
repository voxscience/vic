# 0112: B2 redesign: estimand, worst-case verdict rule, B2b on a temporal holdout, vetting-only certification

Date: 2026-12-25 (UTC 05:13). Status: ADOPTED.
Basis: reports/Vic B2 measurement robustness.md (private research report, 4 strands), lessons L39, L59, L61.

## Decisions
1. **Estimand and missing measurements.** Primary: the capability of the vetting if every check runs. A false positive whose path
   to the top tier was cut by a check that did not run (not measured, INCOMPLETE, timeout, outage, guard refusal) counts as if it
   reached the top tier. The operational result (as run) is reported beside it. Basis: FDA 2007 diagnostic-test guidance section
   6.2; STARD 2015 item 15; Shinkins et al. 2013 (invalid inconclusive results); Horowitz & Manski 2000 (bounds).
2. **Verdict rule (no new number).** One-sided 95% Clopper-Pearson upper bound on the top-tier FP rate: PASS if <= 5% counting
   unmeasured FPs as top tier; FAIL if > 5% from the top-tier FPs alone; otherwise UNRESOLVED. Result files print one-sided bounds
   (run 1's file printed two-sided ones). Wilson and Jeffreys intervals are reported alongside as estimates, never for the verdict.
3. **B2b size: at least 124 TFOP false positives** (two problem objects tolerated; 153 if accrual allows). With 59 and zero
   allowed, a pipeline that truly lets 1% through fails 45% of the time.
4. **Certifying arm: vetting-only** at the TFOP ephemeris (search bypassed, the released review/deep/grading run on the catalogue
   period). End to end is reported beside it with its ephemeris-match rate; FPs not found by the search are counted separately,
   never as passes. Run 1: 34 of 60 FPs left at search, so end to end mostly measured the search.
5. **Run 1 status.** B2 run 1 and its reruns are development evidence, labelled "partially unblinded" (L39: all 104 objects in the
   0083 tuning population), verdict UNRESOLVED. They are reported with a STARD flow table, the worst-case bound and the
   never-in-tuning stratum.
6. **Planet-recall co-condition.** B2b counts only if confirmed planets reach the top tier at no less than a minimum fixed in the
   B2b pre-registration before any B2b object runs (no published value exists; the value and its basis go in that
   pre-registration). This stops a pipeline that rejects everything from passing B2.

## B2b design requirements (pre-registration, hashed before any object runs)
- Sample: TFOP dispositions first assigned after a cutoff later than the last rule change used in tuning; hosts of any tuning
  object excluded; seed, list and sha256 fixed. NEBs reported as their own stratum.
- Harness: from the repository, not copied scripts; per-object job rows with states earned by validated outputs; a stage with
  any guard refusal is ABORTED; execution settings in the data root, never in the frozen code; external inputs snapshotted
  before the measurement phase; label-blind retry policy applied to every failure.
- Stopping: early stop only for failure. Any early pass needs a pre-registered sequential rule.
