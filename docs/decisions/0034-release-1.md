# 0034 Release 1: memory limit, download timeout, Gaia binary check

Date: 2026-12-16 (UTC). Status: accepted.

| Change | Where | Effect |
|---|---|---|
| Memory limit and fewer samples for TRICERATOPS; wider phase bins when a signal has few transits | `tools/fpp.py` | Linux no longer has to kill it at 20 GB |
| Connections that do not answer are dropped after 10 s (were 180 s) | `vic/fetch.py` | faster downloads |
| `dr4_binary` on (0028) | `vic/review.py` | the review rejects a signal at the period, or twice the period, of a Gaia DR4 orbit of a star |

The search rules do not change: 25 stars (54 signals) give identical results with the live release and this one. Every other switch of 0012-0033 is off.
The code for test scores (0025-0028) comes along and only writes to the new table `scores`.

Conditions: the plain gate passes; 30 minutes of watching; back to 7bc3c50 if a check fails.

Result: gate 20261216T1430Z-9547221a1c84 passed, every number equal to the baseline. Live since 2026-12-16 15:25 UTC; backup `vic-v3-20261216T152328Z.db`. Watched until 15:57 UTC:
no restart, no worker lost. The queue was empty, so neither the deep checks nor the Gaia check ran on a new signal in that time. Known fault from before this release: the daily report stops at an
injection with a slightly negative expected SNR (fixed in the release of 0035).
