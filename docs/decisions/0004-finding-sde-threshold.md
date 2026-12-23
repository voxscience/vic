# 0004 Finding: the SDE threshold discards strong signals on sparse, multi-year coverage

Date: 2026-12-14. Status: finding recorded.

Evidence: first gate truth set (run 20261214T042556Z-gate-18cff1, commit 53bd2fc). Example TIC 4610830
(K2-138; TESS sectors 42 and 70, baseline 785 d): an injected 3.6 Earth-radius planet (1,730 ppm, P = 2.77 d,
11 transits) is the highest periodogram peak (SNR 11.2) but has SDE 6.8, below the search threshold of 8, so
the search stops and records nothing (tools/debug_search.py). Sparse coverage spread over years makes the
periodogram noisy and lowers SDE for real signals.

Early injection recovery (first 41 of 100 gate stars): 3 of 41 recovered. Many injected planets are below any
detection limit by design (radius 0.7-4 Earth radii, log-uniform), so this number is not yet a completeness
estimate; the full truth meter will give one by radius and period.

Proposed change (Phase 1, improvement 2): replace the fixed SNR/SDE thresholds with thresholds set from the
measured false-alarm distribution in inverted and scrambled light curves, as a function of coverage. To be
accepted only through tools/gate.py with a recorded false-alarm rate.

Candidate B per-star false-alarm test (run 20261214T042556Z-fap-f81704, tools/fap_star.py): 1 of 400
scrambled or inverted copies of TIC 160585062's own light curve produced a periodic signal at least as strong
as B (SNR 11.05); FAP = 0.005 (permutation estimate). B remains a candidate.
