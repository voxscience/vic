# 0049: Gaia DR4 answers are kept

Date: 2026-12-22. Status: proposed.

## Why
Each review sends about 12 Gaia DR4 queries (a cone search, then one per table) and kept none of the answers. On 2026-12-21/22 the
archive answered 503 for hours: every review postponed, the review backlog and the reference strict yield suffered, and the
regression gate (168 known-TOI reviews, the same stars every time) could not finish.

## Rule
gaia_dr4.target() stores each answer (including "no source") keyed by position and Tmag, and returns the stored answer next time.
DR4 is a fixed data release, so a stored answer is the answer. Failures are never stored (NetworkError still postpones). Gate
trials share one cache file in the archive file cache (VIC_FILE_CACHE); production keeps state/gaia_dr4_cache.sqlite.
Tests: tests/test_gaia_dr4_retry.py.
