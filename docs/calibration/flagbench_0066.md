# Flag accuracy (decision 0066, trust test A4)

Objects: 600; measured 524 (planets 296, false positives 228); errors 76: RuntimeError('no 2-minute data') 76

| Flag | Planets flagged (A4: <= 2%) | 95% | False positives flagged (catch) | 95% | A4 |
|---|---|---|---|---|---|
| variable-star | 15 of 296 (5.1%) | 3.1%-8.2% | 57 of 228 (25.0%) | 19.8%-31.0% | FAIL |
| secondary | 9 of 296 (3.0%) | 1.6%-5.7% | 50 of 228 (21.9%) | 17.0%-27.7% | FAIL |
| odd/even | 8 of 296 (2.7%) | 1.4%-5.2% | 20 of 228 (8.8%) | 5.8%-13.2% | FAIL |
| duration-vs-star | 0 of 296 (0.0%) | 0.0%-1.3% | 23 of 228 (10.1%) | 6.8%-14.7% | pass |
| centroid | 3 of 296 (1.0%) | 0.3%-2.9% | 7 of 228 (3.1%) | 1.5%-6.2% | pass |
| too-few-transits | 4 of 296 (1.4%) | 0.5%-3.4% | 5 of 228 (2.2%) | 0.9%-5.0% | pass |
| not-in-both-halves | 2 of 296 (0.7%) | 0.2%-2.4% | 7 of 228 (3.1%) | 1.5%-6.2% | pass |
| too-large(EB?) | 1 of 296 (0.3%) | 0.1%-1.9% | 6 of 228 (2.6%) | 1.2%-5.6% | pass |
| one-transit-dominates | 0 of 296 (0.0%) | 0.0%-1.3% | 4 of 228 (1.8%) | 0.7%-4.4% | pass |

Any flag: planets 33 of 296 (11.1%); false positives 108 of 228 (47.4%).
Flags are computed at the TOI catalogue ephemeris (period, epoch, duration), so search luck does not enter.
