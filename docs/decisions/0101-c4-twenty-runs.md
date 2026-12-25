# 0101: trust test C4 - the validated FPP level counts only from >= 20 TRICERATOPS runs

Status: ADOPTED for the next trial gate (2026-12-24 19:13 UTC). Method change (no threshold changed).

## Problem
Trust test C4 (0060): "at least 20 runs, mean and spread reported; FPP < 0.015 and NFPP < 1e-3 to be called statistically
validated, otherwise candidate". The deep stage runs TRICERATOPS 5 times (vic/deep.py, tools/fpp.py argument 5) and the
scorecard's criterion A1 granted its gold level from that 5-run mean. The 7 GOLD objects were re-run 20 times
(ops/measure/fpp20.sh, state/fpp20, 2026-12-22) and the vetting sheets print the 20-run mean, s.d. and range, but nothing
required it.

## Decision
1. tools/evidence_standard.py, criterion A1: the gold level (FPP < 0.015 and NFPP < 1e-3, Giacalone et al. 2021) needs the mean of
   >= 20 runs; the 5-run deep-stage mean can give at most silver ("likely planet", FPP < 0.5). The 20-run result belongs to the
   object (same star, period within 0.1%, as in 0096), so an earlier search of the same object uses it.
2. The deep stage keeps 5 runs as a screen (time: one run takes ~100-120 s per object here; 20 runs on every lead would add
Every object whose 5-run screen reaches the gold level gets the 20-run measurement
   (ops/measure/fpp20.sh) before it can be GOLD.
3. Wording unchanged: Vic never says "validated"; sheets say "Trust test C4 threshold met/not met" and that a low FPP is not a
   validation (TRICERATOPS itself is being calibrated, 0062 TRI).

## Check (snapshot ~/sheet-root, 2026-12-24 19:13 UTC)
Release scorecard code vs this change on the same snapshot: GOLD 4 = 4, SILVER 41 = 41, BRONZE 103 = 103 (no tier changes:
every gold-level FPP already has a 20-run result). An intermediate version that looked the 20-run file up by signal id demoted
TIC 21031853 through its earlier duplicate search (no 20-run file under that id): fixed by item 1's object rule.

## C4 status after this change
Every GOLD object: 20 runs, FPP mean 0.0012-0.0090, s.d. reported, NFPP mean < 1e-3 (sheets, state/fpp20). C4 can be recorded
PASS once this rule is in a gated release.
