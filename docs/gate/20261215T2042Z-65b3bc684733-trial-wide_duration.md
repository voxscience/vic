# Gate 20261215T2042Z-65b3bc684733-trial-wide_duration

Commit 65b3bc6847337f6e2fdb69f9fdc20777fbddfcbd on HEAD; settings hash 775101542a56b685; run 20261215T204207Z-gate-647e88.

TRIAL with switches on: wide_duration. Evidence for a decision only; does not certify production (tools/gate_status.py ignores trials).

Result: **FAILED**

| Check | Value | Pass |
| --- | --- | --- |
| Unit tests | 1 failed, 109 passed in 27.61s | False |
| Known-TOI review | 146 of 168 pass (minimum 140) | True |
| Injections recovered as CANDIDATE | 11 of 100 (any verdict: 14) | True |
| False CANDIDATEs, inverted copies | 0 in 100 stars | True |
| False CANDIDATEs, scrambled copies | 1 in 97 stars | (combined above) |
| completeness_snr_9_up (decision 0011) | 0.489 (baseline 0.441) | True |
| escapes (decision 0011) | 3 (baseline 2) | True |
| known_found (decision 0011) | 172 (baseline 168) | True |
| known_kept (decision 0011) | 142 (baseline 125) | True |

## The five numbers (decision 0011)

1. Completeness by expected SNR

| expected SNR | injected | detected at P | recovered | C (1 sigma) |
|---|---|---|---|---|
| 0-5 | 265 | 0 | 0 | 0.00 (0.00-0.00) |
| 5-7 | 23 | 1 | 0 | 0.00 (0.00-0.04) |
| 7-8 | 12 | 2 | 0 | 0.00 (0.00-0.08) |
| 8-9 | 12 | 1 | 0 | 0.00 (0.00-0.08) |
| 9-10 | 8 | 3 | 1 | 0.12 (0.05-0.28) |
| 10-12 | 13 | 3 | 2 | 0.15 (0.08-0.28) |
| 12-15 | 17 | 11 | 6 | 0.35 (0.25-0.47) |
| 15-20 | 18 | 14 | 11 | 0.61 (0.49-0.72) |
| 20-30 | 17 | 8 | 5 | 0.29 (0.20-0.41) |
| 30-100 | 62 | 53 | 41 | 0.66 (0.60-0.72) |
| >100 | 53 | 48 | 26 | 0.49 (0.42-0.56) |

   Outcomes: no_detection 268, recovered 92, masked_out 69, below_threshold 34, vetted_out:too-few-transits+not-in-both-halves 10, vetted_out:matches-known-object 10, vetted_out:too-few-transits 4, vetted_out:odd/even 4, vetted_out:variable-star 2, vetted_out:centroid 2, vetted_out:secondary 1, vetted_out:one-transit-dominates+too-few-transits 1, vetted_out:duration-vs-star 1, vetted_out:centroid+one-transit-dominates+too-few-transits 1, alias:P/2 1.

2. Escapes: CANDIDATEs in null copies

| detected SNR | scrambled TCEs | CANDIDATEs | per 1k (488 copies) | inverted TCEs | CANDIDATEs | per 1k (100 copies) |
|---|---|---|---|---|---|---|
| 7-8 | 4 | 0 | 0.00 | 1 | 0 | 0.00 |
| 8-9 | 1 | 0 | 0.00 | 0 | 0 | 0.00 |
| 9-10 | 2 | 0 | 0.00 | 1 | 0 | 0.00 |
| 10-12 | 3 | 0 | 0.00 | 1 | 0 | 0.00 |
| 12-15 | 5 | 0 | 0.00 | 0 | 0 | 0.00 |
| 15-20 | 5 | 1 | 2.05 | 3 | 0 | 0.00 |
| 20-30 | 9 | 2 | 4.10 | 1 | 0 | 0.00 |
| 30-100 | 3 | 0 | 0.00 | 0 | 0 | 0.00 |

   Total per 1,000 copies: scrambled 6.15, inverted 0.00.

3. Known TOIs: 172 found, 142 kept as CANDIDATE, of 210.

4. Evidence tiers: GOLD 1, SILVER 24, BRONZE 34.

   - SILVER TIC 353855214 (signal 12584), short of GOLD on: A2:silver
   - SILVER TIC 288390777 (signal 5414), short of GOLD on: A2:silver
   - SILVER TIC 306990399 (signal 782), short of GOLD on: A2:silver
   - SILVER TIC 470984719 (signal 9613), short of GOLD on: C5:silver, A2:silver
   - SILVER TIC 55450156 (signal 968), short of GOLD on: A1:silver, A2:silver
   - SILVER TIC 29778632 (signal 17826), short of GOLD on: D2:silver, A2:silver
   - SILVER TIC 422517429 (signal 6993), short of GOLD on: D2:silver, A2:silver
   - SILVER TIC 383313006 (signal 450), short of GOLD on: A1:silver, A2:silver
   - SILVER TIC 4161599 (signal 16498), short of GOLD on: D2:silver, A2:silver
   - SILVER TIC 298070500 (signal 824), short of GOLD on: D2:silver, A2:silver
   - SILVER TIC 220036349 (signal 9880), short of GOLD on: A1:silver, A2:silver
   - SILVER TIC 271795373 (signal 6274), short of GOLD on: C2:silver, A2:silver
   - SILVER TIC 309616710 (signal 17864), short of GOLD on: S4:silver, A1:silver, A2:silver
   - SILVER TIC 340458804 (signal 452), short of GOLD on: D3:silver, A1:silver, A2:silver
   - SILVER TIC 149302744 (signal 1071), short of GOLD on: D2:silver, A1:silver, A2:silver
   - SILVER TIC 82452140 (signal 955), short of GOLD on: D2:silver, D3:silver, A1:silver, A2:silver
   - SILVER TIC 160585062 (signal 1185), short of GOLD on: D2:silver, C2:silver, A1:silver, A2:silver
   - SILVER TIC 38680704 (signal 16454), short of GOLD on: D2:silver, S4:silver, A1:silver, A2:silver
   - SILVER TIC 445858337 (signal 18852), short of GOLD on: D2:silver, S4:silver, A1:silver, A2:silver
   - SILVER TIC 198478908 (signal 18059), short of GOLD on: D2:silver, S4:silver, A1:silver, A2:silver
   - SILVER TIC 445837596 (signal 1099), short of GOLD on: D1:silver, D2:silver, C3:silver, A2:silver
   - SILVER TIC 38952118 (signal 12321), short of GOLD on: D1:silver, D2:silver, A1:silver, A2:silver
   - SILVER TIC 273396582 (signal 7211), short of GOLD on: D1:silver, D2:silver, C3:silver, A1:silver, A2:silver
   - SILVER TIC 154940895 (signal 3834), short of GOLD on: D1:silver, D2:silver, C2:silver, C4:silver, A1:silver, A2:silver

5. Runtime: 0.453 s per search over 1288 searches; whole gate 32 min.
