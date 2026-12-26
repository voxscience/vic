# 0092: Trust test D1 - injection completeness of the hunt

Date: 2026-12-24 (UTC 06:25, before any run).
(Claude). Status: ADOPTED as a scored test (trust standard 15 -> 16). Gates resumption of the hunt with A1-A6.

## Why
Every test so far starts from planets Vic found. None measures how many planets in the data the hunt finds at all - 11 of the
hunt's 26 decision points (search stop, signal slots, mask width, aliases, period range, duration grid, single-transit threshold,
glitch filter, binning, fill limit, known-match tolerance) were never calibrated. Kepler and LEO-Vetter measure this by injecting
synthetic transits into real light curves and running the unchanged pipeline (Christiansen et al. 2016, 2020; Thompson et al. 2018
§7.3; Kunimoto et al. 2025 §6). Research: reports/Vic trust test completeness.md (private).

## Method (tools/completeness.py, sha256 cac95b2a433ced8e...)
Hosts: ops/calibration/sample_d1.preregistered.json (sha256 2af63e43...93c0): 1,000 stars the hunt searched (DONE, 2-minute
data, Tmag 7-13.5) with no TOI and in no earlier pre-registered sample (overlap asserted zero, L39). Per host 3 planet copies
(batman, quadratic limb darkening; P log-uniform 0.5-100 d with >= 2 transits in the data; b 0-0.9; depth set for expected
white-noise SNR uniform 4-30) and 1 null copy (control). Unchanged production search with the release-candidate switches.

## Pass mark (fixed now)
Among planet copies with expected SNR >= 12 and >= 5 transits in the data: share recovered at the injected period with verdict
CANDIDATE, one-sided 95% lower bound >= 90% -> PASS; upper bound < 90% -> FAIL; else UNRESOLVED. Target 95%.
Source: LEO-Vetter 96.2% completeness at SNR > 12 and >= 5 transits (Kunimoto et al. 2025 §6.1); Kepler DR25 detection plateau
97.3% (Christiansen et al. 2020). 90% is derived (room for vetting losses: DR25 vetting completeness 85.2% overall).
Reported with it: completeness by SNR bin, period and transit count; the search-only rate (found at any verdict); loss causes.
Control: null copies matched at the drawn period must be <= 1% (chance level); otherwise the match is too lenient and D1 is void.
Caveat fixed now: expected SNR is white-noise; Vic's red-noise SNR on the same copies is recorded so the relation can be measured.

## Amendment 1 (2026-12-24 20:25 UTC, R Carter): graded by decision 0105
D1 passes when D1a (detection at expected red-noise SNR >= 15, >= 4 transits) and D1b (vetting at measured red-noise SNR > 12,
>= 5 transits) each have a one-sided 95% lower bound >= 90%. The mark above (expected white-noise SNR) is still reported.
