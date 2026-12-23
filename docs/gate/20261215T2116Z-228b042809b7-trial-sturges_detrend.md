# Gate 20261215T2116Z-228b042809b7-trial-sturges_detrend

Commit 228b042809b7348acc87d4fd36f9604c71511da0 on HEAD; settings hash 89a35124a10e4c05; run 20261215T211640Z-gate-a7c7e9.

TRIAL with switches on: sturges_detrend. Evidence for a decision only; does not certify production (tools/gate_status.py ignores trials).

Result: **FAILED**

| Check | Value | Pass |
| --- | --- | --- |
| Unit tests | 110 passed in 30.98s | True |
| Known-TOI review | 146 of 168 pass (minimum 140) | True |
| Injections recovered as CANDIDATE | 12 of 100 (any verdict: 16) | True |
| False CANDIDATEs, inverted copies | 1 in 100 stars | True |
| False CANDIDATEs, scrambled copies | 1 in 97 stars | (combined above) |
| completeness_snr_9_up (decision 0011) | 0.59 (baseline 0.441) | True |
| escapes (decision 0011) | 20 (baseline 2) | False |
| known_found (decision 0011) | 196 (baseline 168) | True |
| known_kept (decision 0011) | 160 (baseline 125) | True |

## The five numbers (decision 0011)

1. Completeness by expected SNR

| expected SNR | injected | detected at P | recovered | C (1 sigma) |
|---|---|---|---|---|
| 0-5 | 265 | 0 | 0 | 0.00 (0.00-0.00) |
| 5-7 | 23 | 1 | 0 | 0.00 (0.00-0.04) |
| 7-8 | 12 | 3 | 0 | 0.00 (0.00-0.08) |
| 8-9 | 12 | 3 | 1 | 0.08 (0.03-0.20) |
| 9-10 | 8 | 3 | 1 | 0.12 (0.05-0.28) |
| 10-12 | 13 | 7 | 4 | 0.31 (0.20-0.45) |
| 12-15 | 17 | 10 | 8 | 0.47 (0.35-0.59) |
| 15-20 | 18 | 16 | 14 | 0.78 (0.67-0.86) |
| 20-30 | 17 | 10 | 8 | 0.47 (0.35-0.59) |
| 30-100 | 62 | 56 | 50 | 0.81 (0.75-0.85) |
| >100 | 53 | 47 | 26 | 0.49 (0.42-0.56) |

   Outcomes: no_detection 268, recovered 112, masked_out 66, vetted_out:too-few-transits+not-in-both-halves 12, below_threshold 12, vetted_out:matches-known-object 11, alias:P/2 7, vetted_out:too-few-transits 3, vetted_out:centroid 3, vetted_out:odd/even 2, vetted_out:variable-star 1, vetted_out:secondary 1, vetted_out:one-transit-dominates+too-few-transits 1, vetted_out:centroid+one-transit-dominates+too-few-transits 1.

2. Escapes: CANDIDATEs in null copies

| detected SNR | scrambled TCEs | CANDIDATEs | per 1k (488 copies) | inverted TCEs | CANDIDATEs | per 1k (100 copies) |
|---|---|---|---|---|---|---|
| 7-8 | 19 | 0 | 0.00 | 4 | 0 | 0.00 |
| 8-9 | 26 | 0 | 0.00 | 5 | 0 | 0.00 |
| 9-10 | 20 | 2 | 4.10 | 8 | 1 | 10.00 |
| 10-12 | 57 | 4 | 8.20 | 20 | 0 | 0.00 |
| 12-15 | 63 | 5 | 10.25 | 6 | 0 | 0.00 |
| 15-20 | 50 | 3 | 6.15 | 16 | 0 | 0.00 |
| 20-30 | 54 | 4 | 8.20 | 14 | 0 | 0.00 |
| 30-100 | 40 | 1 | 2.05 | 6 | 0 | 0.00 |

   Total per 1,000 copies: scrambled 38.93, inverted 10.00.

3. Known TOIs: 196 found, 160 kept as CANDIDATE, of 210.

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

5. Runtime: 0.95 s per search over 1288 searches; whole gate 39 min.
