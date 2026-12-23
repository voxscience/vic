# Gate 20261215T1456Z-2bca8ddb373d-trial-fpp_tier_only-pink_sde_gate-transit_safe_filter

Commit 2bca8ddb373d4b2612dca27999430fc9b1933d36 on HEAD; settings hash ec8e3700198b8b0f; run 20261215T145620Z-gate-340ee8.

TRIAL with switches on: fpp_tier_only, pink_sde_gate, transit_safe_filter. Evidence for a decision only; does not certify production (tools/gate_status.py ignores trials).

Result: **PASSED**

| Check | Value | Pass |
| --- | --- | --- |
| Unit tests | 83 passed in 22.07s | True |
| Known-TOI review | 149 of 168 pass (minimum 140) | True |
| Injections recovered as CANDIDATE | 11 of 100 (any verdict: 16) | True |
| False CANDIDATEs, inverted copies | 0 in 100 stars | True |
| False CANDIDATEs, scrambled copies | 1 in 97 stars | (combined above) |
| completeness_snr_9_up (decision 0011) | 0.59 (baseline 0.441) | True |
| escapes (decision 0011) | 2 (baseline 2) | True |
| known_found (decision 0011) | 195 (baseline 168) | True |
| known_kept (decision 0011) | 157 (baseline 125) | True |

## The five numbers (decision 0011)

1. Completeness by expected SNR

| expected SNR | injected | detected at P | recovered | C (1 sigma) |
|---|---|---|---|---|
| 0-5 | 265 | 0 | 0 | 0.00 (0.00-0.00) |
| 5-7 | 23 | 1 | 0 | 0.00 (0.00-0.04) |
| 7-8 | 12 | 4 | 0 | 0.00 (0.00-0.08) |
| 8-9 | 12 | 5 | 1 | 0.08 (0.03-0.20) |
| 9-10 | 8 | 4 | 1 | 0.12 (0.05-0.28) |
| 10-12 | 13 | 7 | 1 | 0.08 (0.03-0.18) |
| 12-15 | 17 | 11 | 5 | 0.29 (0.20-0.41) |
| 15-20 | 18 | 17 | 11 | 0.61 (0.49-0.72) |
| 20-30 | 17 | 11 | 7 | 0.41 (0.30-0.53) |
| 30-100 | 62 | 59 | 49 | 0.79 (0.73-0.84) |
| >100 | 53 | 48 | 37 | 0.70 (0.63-0.76) |

   Outcomes: no_detection 263, recovered 112, masked_out 66, below_threshold 32, vetted_out:matches-known-object 12, vetted_out:secondary 3, vetted_out:centroid 3, vetted_out:too-few-transits 2, vetted_out:one-transit-dominates+too-few-transits 2, vetted_out:odd/even 2, vetted_out:variable-star 1, vetted_out:centroid+one-transit-dominates+too-few-transits 1, alias:P/2 1.

2. Escapes: CANDIDATEs in null copies

| detected SNR | scrambled TCEs | CANDIDATEs | per 1k (488 copies) | inverted TCEs | CANDIDATEs | per 1k (100 copies) |
|---|---|---|---|---|---|---|
| 7-8 | 143 | 0 | 0.00 | 25 | 0 | 0.00 |
| 8-9 | 155 | 0 | 0.00 | 26 | 0 | 0.00 |
| 9-10 | 81 | 0 | 0.00 | 21 | 0 | 0.00 |
| 10-12 | 145 | 0 | 0.00 | 31 | 0 | 0.00 |
| 12-15 | 127 | 0 | 0.00 | 24 | 0 | 0.00 |
| 15-20 | 100 | 0 | 0.00 | 19 | 0 | 0.00 |
| 20-30 | 84 | 2 | 4.10 | 15 | 0 | 0.00 |
| 30-100 | 44 | 0 | 0.00 | 7 | 0 | 0.00 |
| >100 | 0 | 0 | 0.00 | 1 | 0 | 0.00 |

   Total per 1,000 copies: scrambled 4.10, inverted 0.00.

3. Known TOIs: 195 found, 157 kept as CANDIDATE, of 210.

4. Evidence tiers: GOLD 0, SILVER 2, BRONZE 57.

   - TIC 29778632 (signal 17825): GOLD -> BRONZE; C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A2:silver
   - TIC 353855214 (signal 12584): SILVER -> BRONZE; C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A2:silver
   - TIC 288390777 (signal 5414): SILVER -> BRONZE; C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A2:silver
   - TIC 306990399 (signal 782): SILVER -> BRONZE; C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A2:silver
   - TIC 55450156 (signal 968): SILVER -> BRONZE; C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A1:silver, A2:silver
   - TIC 422517429 (signal 6993): SILVER -> BRONZE; D2:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A2:silver
   - TIC 383313006 (signal 450): SILVER -> BRONZE; C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A1:silver, A2:silver
   - TIC 4161599 (signal 16498): SILVER -> BRONZE; D2:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A2:silver
   - TIC 298070500 (signal 824): SILVER -> BRONZE; D2:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A2:silver
   - TIC 220036349 (signal 9880): SILVER -> BRONZE; C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A1:silver, A2:silver
   - TIC 271795373 (signal 6274): SILVER -> BRONZE; C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A2:silver
   - TIC 309616710 (signal 17864): SILVER -> BRONZE; C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, S4:silver, A1:silver, A2:silver
   - TIC 340458804 (signal 452): SILVER -> BRONZE; D3:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A1:silver, A2:silver
   - TIC 149302744 (signal 1071): SILVER -> BRONZE; D2:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A1:silver, A2:silver
   - TIC 82452140 (signal 955): SILVER -> BRONZE; D2:silver, D3:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A1:silver, A2:silver
   - TIC 160585062 (signal 1185): SILVER -> BRONZE; D2:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A1:silver, A2:silver
   - TIC 38680704 (signal 16454): SILVER -> BRONZE; D2:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, S4:silver, A1:silver, A2:silver
   - TIC 445858337 (signal 18852): SILVER -> BRONZE; D2:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, S4:silver, A1:silver, A2:silver
   - TIC 198478908 (signal 18059): SILVER -> BRONZE; D2:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, S4:silver, A1:silver, A2:silver
   - TIC 445837596 (signal 1099): SILVER -> BRONZE; D1:silver, D2:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A2:silver
   - TIC 38952118 (signal 12321): SILVER -> BRONZE; D1:silver, D2:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A1:silver, A2:silver
   - TIC 273396582 (signal 7211): SILVER -> BRONZE; D1:silver, D2:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A1:silver, A2:silver
   - TIC 154940895 (signal 3834): SILVER -> BRONZE; D1:silver, D2:silver, C1:not measured, C2:not measured, C3:not measured, C4:not measured, S3:not measured, A1:silver, A2:silver
   - SILVER TIC 470984719 (signal 9613), short of GOLD on: C5:silver, A2:silver
   - SILVER TIC 29778632 (signal 17826), short of GOLD on: D2:silver, A2:silver

5. Runtime: 1.311 s per search over 1288 searches; whole gate 241 min.


## Correction to part 4 (2026-12-15)

The trial folder lacked the candidate packages, so C1-C4 and S3 read "not measured" and most tiers dropped. With the packages in place the same
commit and switches give GOLD 1, SILVER 24, BRONZE 34, and no signal changes tier.
