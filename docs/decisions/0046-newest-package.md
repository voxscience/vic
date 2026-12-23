# 0046: A distinct planet is graded by its newest package

Date: 2026-12-21. Status: accepted.
changes. Stricter than before.

## Why
One star and period packaged twice (a re-detection) counts as one planet (decision 0041 T1). Until now that planet took the
tier of its BEST package. Two problems:
- TIC 288390777: package 5414 (search of 2026-12-13, 6 transits in the hunt) is GOLD; package 182236 (search of 2026-12-19,
  9 transits) of the same signal measures odd/even 3.11 sigma, over the limit of 3 for both GOLD and SILVER, so it is BRONZE.
  More data moved the odd/even difference past the limit; the best-package rule hid that.
- TRICERATOPS is a Monte Carlo calculation. Every re-detection adds another draw, so "best of n packages" drifts towards GOLD
  without any new evidence.

## Rule
Packages of one star whose periods agree within 0.1% are one planet, graded by the package of the newest signal (highest
signal id). Each search uses every light curve available then and data only accumulate, so the newest package is the one on the
most data. Older packages are kept and listed, never deleted. Applied in the scoreboard, the GOLD dossier and the dashboard.

## Effect (scorecards of 2026-12-21T23:46Z)
Distinct GOLD 9 -> 8 (TIC 288390777 to BRONZE), SILVER 64, BRONZE 55 -> 56. No other GOLD planet has a lower-tier newer
package.

## Follow-up (v4)
Re-searches on unchanged data still create new signal rows that are reviewed and deep-checked again (wasted deep time, extra
Monte Carlo draws). The review should carry an earlier review forward when the star's searched light curves are unchanged.

## Amendment (2026-12-22): newest FULLY MEASURED package
The first hourly automatic rescore took in 21 new packages (re-detections packaged on 2026-12-20/21). Their K1 archive
cross-match and their full-frame difference image (A2) had not been run yet, so the plain newest-package rule dropped TIC
306990399 and 470268692 from GOLD for a missing measurement, not for new evidence. Rule now: a planet is graded by its newest
package that has every measurement an older package of it has ("not measured" results, and A2 with neither a 2-minute nor a
full-frame difference image result, count as missing). A newer package waiting for a measurement is listed as such and does not
decide until measured; a measured failure on the newest package still decides (TIC 288390777). The hourly job now refreshes the
archive cross-match and runs the full-frame difference image for packages that lack them before it rescores.
