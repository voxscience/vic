# Gate 20261223T0645Z-432d4c15cae4-trial-detrend_biweight_adaptive

Commit 432d4c15cae44259ffc2fef571aec8d8afe769aa on v4-report-fix; settings hash 733ecfcc23eddd08; run 20261223T064535Z-gate-27d1e9.

TRIAL with switches on: detrend_biweight_adaptive. Evidence for a decision only; does not certify production (tools/gate_status.py ignores trials).

Result: **FAILED**

| Check | Value | Pass |
| --- | --- | --- |
| Unit tests | 4 failed, 216 passed in 1341.39s (0:22:21); FAILED tests/test_physfit.py::test_recovers_parameters[0.05-0.6-0.8] - Assert...; FAILED tests/test_v3_phase3.py::test_redetrend_restores_depth - assert (np.fl...; FAILED tests/test_v3_phase3.py::test_native_points - KeyError: 'native'; FAILED tests/test_v3_phase3.py::test_redetrend_removes_shoulders - AssertionE... | False |
| Known-TOI review | 149 of 168 pass (minimum 140) | True |
| Injections recovered as CANDIDATE | 12 of 100 (any verdict: 16) | True |
| False CANDIDATEs, inverted copies | 0 in 100 stars | True |
| False CANDIDATEs, scrambled copies | 1 in 97 stars | (combined above) |
| completeness_snr_9_up (decision 0011) | 0.594 (baseline 0.441) | True |
| escapes (decision 0011) | 2 (baseline 2) | True |
| known_found (decision 0011) | 198 (baseline 168) | True |
| known_kept (decision 0011) | 154 (baseline 125) | True |

## The five numbers (decision 0011)

1. Completeness by expected SNR

| expected SNR | injected | detected at P | recovered | C (1 sigma) |
|---|---|---|---|---|
| 0-5 | 265 | 0 | 0 | 0.00 (0.00-0.00) |
| 5-7 | 23 | 1 | 0 | 0.00 (0.00-0.04) |
| 7-8 | 10 | 3 | 0 | 0.00 (0.00-0.09) |
| 8-9 | 10 | 6 | 0 | 0.00 (0.00-0.09) |
| 9-10 | 8 | 4 | 1 | 0.12 (0.05-0.28) |
| 10-12 | 12 | 8 | 0 | 0.00 (0.00-0.08) |
| 12-15 | 20 | 11 | 5 | 0.25 (0.17-0.36) |
| 15-20 | 19 | 17 | 11 | 0.58 (0.46-0.69) |
| 20-30 | 18 | 12 | 6 | 0.33 (0.23-0.45) |
| 30-100 | 62 | 60 | 51 | 0.82 (0.77-0.87) |
| >100 | 53 | 48 | 40 | 0.75 (0.69-0.81) |

   Outcomes: no_detection 262, recovered 114, masked_out 64, below_threshold 34, vetted_out:matches-known-object 12, vetted_out:secondary 3, vetted_out:centroid 3, vetted_out:odd/even 2, vetted_out:centroid+one-transit-dominates+too-few-transits 2, alias:P/2 2, vetted_out:too-few-transits 1, vetted_out:centroid+too-few-transits 1.

2. Escapes: CANDIDATEs in null copies

| detected SNR | scrambled TCEs | CANDIDATEs | per 1k (488 copies) | inverted TCEs | CANDIDATEs | per 1k (100 copies) |
|---|---|---|---|---|---|---|
| 7-8 | 132 | 0 | 0.00 | 22 | 0 | 0.00 |
| 8-9 | 128 | 0 | 0.00 | 38 | 0 | 0.00 |
| 9-10 | 128 | 0 | 0.00 | 22 | 0 | 0.00 |
| 10-12 | 180 | 0 | 0.00 | 26 | 0 | 0.00 |
| 12-15 | 121 | 0 | 0.00 | 27 | 0 | 0.00 |
| 15-20 | 94 | 0 | 0.00 | 17 | 0 | 0.00 |
| 20-30 | 47 | 2 | 4.10 | 11 | 0 | 0.00 |
| 30-100 | 55 | 0 | 0.00 | 5 | 0 | 0.00 |
| >100 | 0 | 0 | 0.00 | 2 | 0 | 0.00 |

   Total per 1,000 copies: scrambled 4.10, inverted 0.00.

3. Known TOIs: 198 found, 154 kept as CANDIDATE, of 210.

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

5. Runtime: 0.892 s per search over 1288 searches; whole gate 44 min.
