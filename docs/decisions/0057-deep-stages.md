# 0057: P2 step 1, deep checks: TRICERATOPS memory budget, stage-1 checkpoint, per-stage timings

Date: 2026-12-22. Status: proposed.

## Why
151 leads wait for deep checks. Recent INCOMPLETE outcomes: "out of memory even with the fewest samples" (4) and "timed out
(TESScut download)" (3). Each daily retry of an INCOMPLETE lead repeated the whole verification (downloads, difference images)
before reaching TRICERATOPS again. And nothing recorded where a lead's time went.

## Change
1. TRICERATOPS memory budget: a run takes one of `tri_slots` (2) slots shared by all deep processes (file locks) and starts only
   when MemAvailable >= `tri_need_gb` (10 GB; peak measured 9.9 GB), waiting up to 30 minutes. The verification step is not limited (network-bound), so
   `workers` goes 2 -> 3: three leads verify at once, at most two run TRICERATOPS.
2. Stage-1 checkpoint: ExoFOP + verification results are saved in state/deep_stage1/<signal>.json, keyed by the fit and the code
   commit; a retry with the same fit and code goes straight to TRICERATOPS.
3. TRICERATOPS runs with one BLAS thread and MALLOC_ARENA_MAX=2. The "out of memory" aborts came from address space reserved by
   threads, not real use: TIC 41313543 failed even at 30,000 samples; this way it ran at 1,000,000 samples (FPP 0.093, peak 9.9 GB, 12 min).
4. reviews.deep gains `seconds`: exofop, verify, triceratops_wait, triceratops (and stage1_reused). These direct the next P2 step
   (download prefetch as its own task).

## Fidelity
Same checks, same inputs, same order of decisions; a reused stage 1 is the same computation on the same code and fit.
Unit tests: slots are exclusive and allow exactly `tri_slots` at once (tests/test_deep_slots.py); full suite passes.
