# 0105: D1 measured like-for-like with its benchmarks (detection and vetting separately, red-noise SNR)

Date: 2026-12-24 (UTC 20:25). Status: ADOPTED.
development result was seen; disclosed). Would amend 0092 before the graded run on the release candidate.

## Problem (research_notes/Vic D1 completeness remediation/completeness_definitions.md)
0092's mark (>= 90% of copies with expected WHITE-noise SNR >= 12 and >= 5 transits reach CANDIDATE) cites two benchmarks that
measure something else:
- LEO-Vetter 96.19% (Kunimoto et al. 2025, Eq. 14) is VETTING completeness: injections the search already recovered (BLS SNR > 9,
  >= 3 transits), binned by the MEASURED signal-to-pink-noise SNR (Pont et al. 2006; Hartman & Bakos 2016); thresholds tuned on
  the same injections (in-sample); QLP light curves of M dwarfs.
- Kepler DR25 97.3% (Christiansen et al. 2020) is DETECTION completeness (pipeline only, no vetting) at expected MES >= 15, which
  uses CDPP at the transit duration and so includes red noise; for stars with high correlated noise the plateau is near 90%.
- The DR25 Robovetter kept 85.2% of recovered injections (Thompson et al. 2018); pipeline plus vetting costs 5-10 points.
0092 itself flagged the white-noise axis as a caveat. Vic's CANDIDATE rule uses red-noise SNR, so at expected white SNR 12 many
copies have red SNR 8-12, below LEO's own detection floor of 9.

## Proposed definition (D1 passes when D1a and D1b pass; one-sided 95% bounds, decision 0069)
- D1a detection: copies with expected red-noise SNR >= 15 (tools/completeness.py snr_red_exp: depth / sqrt(white^2/n +
  sigma_r^2/N_tr), the pipeline's red_noise estimator on the uninjected curve) and >= 4 transits, found at the injected period
  at any verdict: lower bound >= 90% (Kepler plateau 97.3% for quiet stars, ~90% for high correlated noise).
- D1b vetting: copies found at the injected period with measured red-noise SNR > 12 and >= 5 transits, reaching CANDIDATE:
  lower bound >= 90% (LEO 96.19%, in-sample; DR25 Robovetter 85.2% overall).
- Reported, no mark: end-to-end completeness at expected red SNR >= 15 and >= 5 transits (benchmark arithmetic ~0.973 x 0.962 =
  0.93), the 0092 number on its original axis, completeness by SNR, period, transit count, and every loss cause.

## Amendment 1 (2026-12-24 ~20:45 UTC, before any graded copy; R Carter: "cut time by at least 3/4 ... focus on the problems")
The graded run searches only copies that can enter a mark population: expected white-noise SNR >= 12 (expected red SNR cannot
exceed it, so every D1a copy is kept) and >= 4 transits in the data (D1a needs >= 4, D1b >= 5). Skipped copies are written as
skipped. D1b is defined on measured red SNR > 12: a copy with expected white SNR < 12 that fluctuates above 12 is lost from D1b
(small, disclosed). Null copies are not run; the match-leniency control is the development run's 5/996 (0.5%, <= 1%).
The 0092 number (expected white SNR >= 12, >= 5 transits) is unaffected by the skip.

## Graded result on the v5.2 candidate set (2026-12-25 04:29 UTC)
Commit a43ccd5 with switches 0100, 0107, 0108 (search code identical to release candidate 4f5bb0f: the later commits touch only
supersede bookkeeping, a review query and an opt-in fit prior). 0105 am.1 design (white SNR >= 12, >= 4 transits, no nulls); all 10
shards on the second machine. 3,091 copies: 1,174 outside the mark populations (skipped by design), 1,594 searched, 323 errors
(319 GPU "device unavailable" on the second machine, 4 hosts without 2-min data), excluded as infrastructure failures.
| Mark | Result | One-sided 95% lower | Verdict |
|---|---|---|---|
| D1a detection (expected red SNR >= 15, >= 4 tr) | 923/958 = 96.3% | 95.2% | PASS (mark 90%) |
| D1b vetting (found, measured red SNR > 12, >= 5 tr) | 819/893 = 91.7% | 90.04% | PASS (mark 90%), no margin |
| end-to-end (reported) | 803/894 = 89.8% | 88.0% | reported |
| 0092 original (white SNR >= 12, >= 5 tr), reported | 1,085/1,489 = 72.9% | 70.9% | reported |
This is the primary result. Decided before any rerun: the 319 GPU-failed copies will be rerun as a supplementary check and reported
whichever way it goes; the primary result is not replaced by it (no optional stopping at the edge).
Report: ~/m3/d1rc/report.txt (private), merged rows sha256 e9c5764adfae0466.

## Supplementary result: complete data (2026-12-25 04:54 UTC)
The 319 GPU-failed copies were rerun on the same commit and switches (4 errors left, no 2-min data). Complete set: D1a 1016/1053 =
96.5% (lower 95.4%) PASS; **D1b 898/982 = 91.4% (lower 89.8%) UNRESOLVED**; end-to-end 883/986 = 89.6% (lower 87.8%).
The primary result was stated in advance not to be replaced by this rerun, to rule out re-rolling toward a pass. The rerun went the
other way. Excluding failed copies is the less complete analysis (FDA 2007 section 6.2; STARD 2015 item 15), so D1 is recorded
OPEN (UNRESOLVED): the vetting completeness sits on the 90% mark, and neither result can be called a clear pass.
Rows: ~/m3/d1sup/merged.jsonl (private), sha256 bbf571ddeebbeb0b.
