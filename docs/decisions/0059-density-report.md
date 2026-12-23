# 0059: report the robust stellar-density bound, not the fitted-b ratio

Date: 2026-12-23. Status: adopted.

## Problem
Package reports (REPORT.md) and submission drafts printed `rho_ratio` under the label "transit-derived / catalogue stellar density".
`rho_ratio` uses the impact parameter fitted from the trapezoid ingress, which review.py itself documents as unmeasurable for shallow
transits (it drives b toward 1 and the density 10-30x low). The check that decides (review.py, "transit too long for this star")
correctly uses `rho_max_ratio`, the density implied at b = 0, which is the maximum the transit allows. A reader seeing values such as
0.03-0.05 would reasonably take them as a blend signature. For the eight candidates reviewed on 2026-12-23 the robust bound is
0.74-1.72, consistent with their host stars.

## Change
REPORT.md and tools/build_submission.py print `rho_max_ratio` with its meaning. `rho_ratio` stays in fit.json (data), unprinted.
Existing packages are regenerated after deployment (tools/rereview.py), and the correction is noted in public records.
