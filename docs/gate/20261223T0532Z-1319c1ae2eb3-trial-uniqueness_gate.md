# Gate 20261223T0532Z-1319c1ae2eb3-trial-uniqueness_gate

Commit 1319c1ae2eb3076633eda72c4c7c0b224c03239d on v4-report-fix; settings hash 3e15f654e7372a99; run 20261223T053256Z-gate-913683.

TRIAL with switches on: uniqueness_gate. Evidence for a decision only; does not certify production (tools/gate_status.py ignores trials).

Result: **FAILED**

| Check | Value | Pass |
| --- | --- | --- |
| Unit tests | 214 passed in 119.80s (0:01:59) | True |
| Known-TOI review | 148 of 168 pass (minimum 140) | True |
| Injections recovered as CANDIDATE | 11 of 100 (any verdict: 16) | True |
| False CANDIDATEs, inverted copies | 0 in 100 stars | True |
| False CANDIDATEs, scrambled copies | 2 in 97 stars | (combined above) |
| completeness_snr_9_up (decision 0011) | 0.617 (baseline 0.441) | True |
| escapes (decision 0011) | 10 (baseline 2) | False |
| known_found (decision 0011) | 195 (baseline 168) | True |
| known_kept (decision 0011) | 153 (baseline 125) | True |

## The five numbers (decision 0011)

1. Completeness by expected SNR

| expected SNR | injected | detected at P | recovered | C (1 sigma) |
|---|---|---|---|---|
| 0-5 | 265 | 0 | 0 | 0.00 (0.00-0.00) |
| 5-7 | 23 | 1 | 0 | 0.00 (0.00-0.04) |
| 7-8 | 12 | 4 | 0 | 0.00 (0.00-0.08) |
| 8-9 | 12 | 5 | 0 | 0.00 (0.00-0.08) |
| 9-10 | 8 | 4 | 1 | 0.12 (0.05-0.28) |
| 10-12 | 13 | 7 | 0 | 0.00 (0.00-0.07) |
| 12-15 | 17 | 11 | 4 | 0.24 (0.15-0.35) |
| 15-20 | 18 | 17 | 12 | 0.67 (0.55-0.77) |
| 20-30 | 17 | 11 | 9 | 0.53 (0.41-0.65) |
| 30-100 | 62 | 59 | 52 | 0.84 (0.79-0.88) |
| >100 | 53 | 48 | 38 | 0.72 (0.65-0.77) |

   Outcomes: no_detection 263, recovered 116, masked_out 66, below_threshold 31, vetted_out:matches-known-object 12, vetted_out:secondary 3, vetted_out:centroid 3, vetted_out:variable-star 1, vetted_out:too-few-transits 1, vetted_out:one-transit-dominates+too-few-transits 1, vetted_out:odd/even 1, vetted_out:centroid+one-transit-dominates+too-few-transits 1, alias:P/2 1.

2. Escapes: CANDIDATEs in null copies

| detected SNR | scrambled TCEs | CANDIDATEs | per 1k (488 copies) | inverted TCEs | CANDIDATEs | per 1k (100 copies) |
|---|---|---|---|---|---|---|
| 7-8 | 143 | 0 | 0.00 | 25 | 0 | 0.00 |
| 8-9 | 155 | 0 | 0.00 | 27 | 0 | 0.00 |
| 9-10 | 81 | 0 | 0.00 | 20 | 0 | 0.00 |
| 10-12 | 145 | 1 | 2.05 | 31 | 0 | 0.00 |
| 12-15 | 127 | 3 | 6.15 | 24 | 0 | 0.00 |
| 15-20 | 100 | 1 | 2.05 | 19 | 0 | 0.00 |
| 20-30 | 84 | 4 | 8.20 | 15 | 0 | 0.00 |
| 30-100 | 44 | 1 | 2.05 | 7 | 0 | 0.00 |
| >100 | 0 | 0 | 0.00 | 1 | 0 | 0.00 |

   Total per 1,000 copies: scrambled 20.49, inverted 0.00.

3. Known TOIs: 195 found, 153 kept as CANDIDATE, of 210.

4. Evidence tiers: GOLD 0, SILVER 0, BRONZE 59.

   - TIC 29778632 (signal 17825): GOLD -> BRONZE; S5:not measured
   - TIC 353855214 (signal 12584): SILVER -> BRONZE; S5:not measured
   - TIC 288390777 (signal 5414): SILVER -> BRONZE; S5:not measured, A2:silver
   - TIC 306990399 (signal 782): SILVER -> BRONZE; S5:not measured
   - TIC 470984719 (signal 9613): SILVER -> BRONZE; C5:silver, S5:not measured, S6:silver, A2:silver
   - TIC 55450156 (signal 968): SILVER -> BRONZE; S5:not measured, A1:silver, A2:silver
   - TIC 29778632 (signal 17826): SILVER -> BRONZE; D2:silver, S5:not measured, A2:silver
   - TIC 422517429 (signal 6993): SILVER -> BRONZE; D2:silver, S5:not measured, A2:silver
   - TIC 383313006 (signal 450): SILVER -> BRONZE; S5:not measured, A1:silver, A2:silver
   - TIC 4161599 (signal 16498): SILVER -> BRONZE; D2:silver, S5:not measured, A2:silver
   - TIC 298070500 (signal 824): SILVER -> BRONZE; D2:silver, S5:not measured, A2:silver
   - TIC 220036349 (signal 9880): SILVER -> BRONZE; S5:not measured, A1:silver, A2:silver
   - TIC 271795373 (signal 6274): SILVER -> BRONZE; C2:silver, S5:not measured, A2:silver
   - TIC 309616710 (signal 17864): SILVER -> BRONZE; S5:not measured, S4:silver, A1:silver
   - TIC 340458804 (signal 452): SILVER -> BRONZE; D3:silver, S5:not measured, A1:silver, A2:silver
   - TIC 149302744 (signal 1071): SILVER -> BRONZE; D2:silver, S5:not measured, A1:silver, A2:silver
   - TIC 82452140 (signal 955): SILVER -> BRONZE; D2:silver, D3:silver, S5:not measured, A1:silver, A2:silver
   - TIC 160585062 (signal 1185): SILVER -> BRONZE; D2:silver, C2:silver, S5:not measured, A1:silver, A2:silver
   - TIC 38680704 (signal 16454): SILVER -> BRONZE; D2:silver, S5:not measured, S6:not measured, S4:silver, A1:silver, A2:silver
   - TIC 445858337 (signal 18852): SILVER -> BRONZE; D2:silver, S5:not measured, S4:silver, A1:silver, A2:silver
   - TIC 198478908 (signal 18059): SILVER -> BRONZE; D2:silver, S5:not measured, S4:silver, A1:silver, A2:silver
   - TIC 445837596 (signal 1099): SILVER -> BRONZE; D1:silver, D2:silver, C3:silver, S5:not measured, A2:silver
   - TIC 38952118 (signal 12321): SILVER -> BRONZE; D1:silver, D2:silver, S5:not measured, A1:silver, A2:silver
   - TIC 273396582 (signal 7211): SILVER -> BRONZE; D1:silver, D2:silver, C3:silver, S5:not measured, A1:silver, A2:silver
   - TIC 154940895 (signal 3834): SILVER -> BRONZE; D1:silver, D2:silver, C2:silver, C4:silver, S5:not measured, A1:silver, A2:silver

5. Runtime: 1.283 s per search over 1288 searches; whole gate 33 min.
