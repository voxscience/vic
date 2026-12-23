# 0053: S5, secondary-eclipse false-alarm probability against the star's own noise (required for GOLD)

Date: 2026-12-22. Status: adopted.
Adds a criterion; loosens nothing. S2 (secondary <= 3 sigma) stays.

## Why
S2 is the deepest box dip of the transit duration among 41 trial phases (0.25-0.75). A maximum over many trials: on the 9 GOLD
stars pure noise gives a median of 2.1-2.5 sigma, and red noise raises it further. All 9 GOLD planets sat at 1.8-2.9 sigma, so S2
alone could not tell a real shallow secondary eclipse from noise.

## Rule
tools/secondary_fap.py (same light curve and fit as the search, primary transits masked): observed S = the S2 statistic at the
candidate's period; nulls = the same statistic at 1000 wrong periods (P x (1+u), 2% <= |u| <= 25%, away from simple ratios),
which smear out a real secondary eclipse but keep the star's noise, gaps and cadence. FAP = (1 + #nulls >= S) / 1001.
S5 GOLD: FAP >= 0.05. SILVER: FAP >= 0.01. Not measured = not GOLD. Results in state/secondary/; the hourly job measures
GOLD and provisional planets first (about 20 s each).

## Check
- Same statistic: recomputed S2 equals the pipeline's stored value on all 9 GOLD stars.
- 9 GOLD (2026-12-22): 8 pass (FAP 0.11-0.48); TIC 275509464 fails GOLD (masked secondary 3.44 sigma, FAP 0.028), SILVER.
- Controls (catalogue objects, analysed with the target not masked):
  - 32 planet-like signals (6 confirmed, 26 TOI planet candidates, rp 1-6 Re, P 3-30 d, SNR >= 12): of the 18 that pass S2,
    S5 rejects 1 (TIC 146523262, S2 2.86, FAP 0.023): 6%, as the 0.05 level implies.
  - 39 catalogued eclipsing binaries / false positives: S2 alone catches 27, S2 + S5 catch 33 (6 more). The other 6 show no
    secondary at all (other kinds of false positive, left to the other checks).
  - An eclipsing binary on a very noisy star had S5 FAP 0.057 but S2 73 sigma: why S5 is added to S2, not a replacement.
- Unit tests: tests/test_secondary_fap.py (grades; same statistic as vet.py; noise passes, injected secondary eclipse fails).

## Limits
A real occultation of a very hot giant planet can fail S5; not relevant for the sub-Neptune GOLD candidates. One-sector stars work
(no scrambling needed). Calibration controls: ~/m3/sec_controls/results.txt.
