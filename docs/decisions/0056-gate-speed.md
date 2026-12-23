# 0056: P4 step 1, gate speed (Gaia breaker + DR3 answer cache + side-by-side untimed steps)

Date: 2026-12-22. Status: proposed.

## Why
The gate took 151 minutes on 82e4965; the known-TOI review step was 135 of them. Measured cause: Gaia. Each review sends ~12 Gaia
queries (DR3 neighbours, DR3 radius, DR4 target + tables). The archive answered trivial queries in 11-15 s and often hung; with
2 tries x 60 s per query a review could wait many minutes. The DR4 answer cache (0049) held only 41 answers after a day (failures
are not stored) and DR3 answers were never cached, so every gate asked Gaia the same ~2,000 questions again.

## Change
1. Circuit breaker in vic/gaia_dr4.py: after 3 consecutive failed Gaia requests every Gaia call fails at once for 10 minutes
   (callers already treat a failure as "Gaia pending", 0050), then one request probes again. Applies to production reviews too.
2. DR3 answers cached like DR4 (fixed release; key = SHA-256 of the query; only answers stored): gaia_neighbours, gaia_star_params.
3. Gate: unit tests, known-TOI review and truth set are independent and untimed: they run side by side. The timed five numbers
   still run alone with the live hunt paused. Review threads 6 -> 10 (network-bound).

## Fidelity
Same queries, same answers (a cached answer is the archive's own text). The breaker only shortens waits that already ended in
"Gaia pending". Unit tests: breaker opens and probes, answers cached and failures not (tests/test_gaia_breaker.py); 151 pass.
The gate itself is the check: review pass count, truth set and five numbers must match the baseline as before.

## Expected
First gate on this commit warms the cache (still Gaia-bound); later gates should spend minutes, not hours, on the review step.
