# Calibration result: blind calibration (decision 0058)

Computed 2026-12-23 18:52 UTC by tools/calib_analyze.py (sha256 9c7bb51b26c4128e). Sample sha256 64015ec1cc0741ce8ea4bcb21643e9fa800d117c8def4715c3d3c380011e2f9d.

## Top tier by label

| Label | Objects | Top tier (primary: K1 excluded) | also K2 excluded | without catalogue rules |
|---|---|---|---|---|
| planet | 60 | 1 (1.7%; 95% 0.3%-8.9%) | 1 (1.7%; 95% 0.3%-8.9%) | 1 (1.7%; 95% 0.3%-8.9%) |
| false_positive | 60 | 0 (0.0%; 95% 0.0%-6.0%) | 0 (0.0%; 95% 0.0%-6.0%) | 0 (0.0%; 95% 0.0%-6.0%) |

## Where each group left the pipeline

| Label | no data | search | review | deep | graded, not top | graded, top (primary) |
|---|---|---|---|---|---|---|
| planet | 0 | 14 | 1 | 13 | 31 | 1 |
| false_positive | 3 | 33 | 3 | 20 | 1 | 0 |

## Deciding rule, by label (counts)

### planet

| Stage | Rule | Objects |
|---|---|---|
| search | WEAK: no flag | 11 |
| graded | A1 silver | 5 |
| graded | CAUTION at review (catalogue rule); S4 silver; A2 silver | 2 |
| search | not found at its period or 1/2, 2x alias | 2 |
| graded | S6 silver; A1 silver | 2 |
| graded | A1 silver; A2 silver; K2 FAIL | 1 |
| graded | D3 FAIL; A1 silver | 1 |
| graded | D3 not measured; S2 FAIL; S5 not measured; S6 silver; A1 silver; A2 silver | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.054, NFPP 8.3e-03 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.978, NFPP 0.0e+00 | 1 |
| graded | CAUTION at review (catalogue rule); S4 silver; A1 silver; A2 silver | 1 |
| graded | CAUTION at review (catalogue rule); S4 silver; K2 FAIL | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.202, NFPP 4.1e-03 | 1 |
| graded | A1 silver; K2 FAIL | 1 |
| graded | D3 not measured; S2 FAIL; S5 not measured; A2 silver | 1 |
| search | WEAK: centroid | 1 |
| graded | D3 not measured; S1 FAIL; S5 not measured; A1 silver; A2 silver | 1 |
| graded | CAUTION at review (catalogue rule); S6 not measured; S4 silver; A1 silver | 1 |
| deep | DEMOTED at deep (difference image): difference image offset 5.0" (3.41 sigma) | 1 |
| graded | D3 not measured; S2 FAIL; S5 not measured; A1 silver | 1 |
| graded | S5 FAIL; A1 silver; A2 silver; K2 FAIL | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.469, NFPP 4.5e-01 | 1 |
| graded | every criterion at top level (K1 excluded) | 1 |
| graded | A2 silver | 1 |
| review | REJECTED: fitted depth only 0.0 sigma | 1 |
| graded | D3 FAIL; S5 silver; A1 silver | 1 |
| deep | DEMOTED at deep (difference image): difference image offset 18.9" (5.52 sigma) | 1 |
| graded | S5 FAIL; A1 silver; K2 FAIL | 1 |
| graded | CAUTION at review (catalogue rule); D3 not measured; C5 silver; S4 silver | 1 |
| graded | CAUTION at review (catalogue rule); S4 silver; A1 silver; K2 FAIL | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.032, NFPP 3.1e-02 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.245, NFPP 2.1e-01 | 1 |
| graded | S6 not measured; A2 silver | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.078, NFPP 1.6e-02 | 1 |
| graded | D3 not measured; S2 FAIL; S5 not measured; A1 silver; A2 silver | 1 |
| deep | DEMOTED at deep (difference image): difference image offset 6.9" (3.64 sigma) | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.997, NFPP 3.6e-11 | 1 |
| deep | DEMOTED at deep (difference image): difference image offset 19.9" (5.9 sigma) | 1 |
| graded | S5 FAIL; A2 silver | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.041, NFPP 4.5e-03 | 1 |
| graded | S5 silver; A1 silver; K2 FAIL | 1 |
| graded | CAUTION at review (catalogue rule); S5 silver; S4 silver; A1 silver | 1 |
| graded | S4 silver; A1 silver; K2 FAIL | 1 |

### false_positive

| Stage | Rule | Objects |
|---|---|---|
| search | WEAK: no flag | 9 |
| search | WEAK: odd/even | 8 |
| search | not found at its period or 1/2, 2x alias | 6 |
| search | WEAK: secondary | 4 |
| no data | NODATA | 3 |
| search | WEAK: duration-vs-star | 2 |
| deep | DEMOTED at deep (noise floor): SNR 13.6 within 1.3x of the inverted-light-curve noise floor 22.0 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.778, NFPP 7.6e-01 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.925, NFPP 1.3e-01 | 1 |
| review | REJECTED: depth differs between sectors (p=4.2e-10) | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.615, NFPP 4.1e-01 | 1 |
| search | WEAK: odd/even,duration-vs-star | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 1.000, NFPP 9.3e-01 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.522, NFPP 5.0e-01 | 1 |
| deep | DEMOTED at deep (difference image): difference image offset 17.5" (3.94 sigma) | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.238, NFPP 7.1e-02 | 1 |
| review | REJECTED: transit too long for this star even for a central transit (max density x0.093 the catalogue value) | 1 |
| search | WEAK: secondary,duration-vs-star | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.156, NFPP 4.4e-02 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.875, NFPP 4.3e-01 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 1.000, NFPP 2.2e-289 | 1 |
| search | WEAK: secondary,variable-star | 1 |
| review | REJECTED: fitted depth only 0.0 sigma | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.948, NFPP 8.4e-01 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.997, NFPP 3.4e-01 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.074, NFPP 1.6e-02 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.595, NFPP 1.3e-01 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.999, NFPP 3.3e-01 | 1 |
| graded | CAUTION at review (catalogue rule); D3 not measured; S2 FAIL; S5 not measured; S6 not measured; S4 silver; A1  | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.063, NFPP 2.8e-02 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.194, NFPP 5.3e-02 | 1 |
| search | WEAK: odd/even,secondary,duration-vs-star | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.052, NFPP 1.6e-02 | 1 |
| deep | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.872, NFPP 6.3e-01 | 1 |

## Every object

| TIC | TOI | Label | Period (d) | Stage | Tier | Top (primary) | Rule |
|---|---|---|---|---|---|---|---|
| 27677846 | 1657.01 | false_positive | 5.63090 | search | - | no | WEAK: secondary |
| 33690636 | 891.01 | false_positive | 4.99915 | search | - | no | not found at its period or 1/2, 2x alias |
| 38603673 | 459.01 | false_positive | 4.42913 | search | - | no | WEAK: odd/even,duration-vs-star |
| 41865539 | 335.01 | false_positive | 1.26092 | search | - | no | not found at its period or 1/2, 2x alias |
| 42123111 | 1334.01 | false_positive | 4.03349 | search | - | no | WEAK: odd/even,secondary,duration-vs-star |
| 64837857 | 6650.03 | false_positive | 8.99651 | deep | - | no | DEMOTED at deep (noise floor): SNR 13.6 within 1.3x of the inverted-light-curve noise floor 22.0 |
| 75208638 | 4257.01 | false_positive | 4.65125 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.997, NFPP 3.4e-01 |
| 78775584 | 2811.01 | false_positive | 5.55538 | no data | - | no | NODATA |
| 81429971 | 598.01 | false_positive | 3.04324 | search | - | no | WEAK: odd/even |
| 90448944 | 1043.01 | false_positive | 1.44156 | search | - | no | WEAK: no flag |
| 95129101 | 1704.01 | false_positive | 3.92998 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.238, NFPP 7.1e-02 |
| 98613492 | 6355.01 | false_positive | 1.06171 | search | - | no | WEAK: odd/even |
| 113553629 | 988.01 | false_positive | 4.30438 | search | - | no | WEAK: odd/even |
| 115446313 | 2284.01 | false_positive | 4.97070 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.074, NFPP 1.6e-02 |
| 118308828 | 4265.01 | false_positive | 3.73540 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.948, NFPP 8.4e-01 |
| 131581531 | 3347.01 | false_positive | 3.05916 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.778, NFPP 7.6e-01 |
| 134396419 | 600.01 | false_positive | 4.36526 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.925, NFPP 1.3e-01 |
| 141631253 | 2987.01 | false_positive | 1.67090 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.194, NFPP 5.3e-02 |
| 180987952 | 581.01 | false_positive | 1.38917 | search | - | no | WEAK: odd/even |
| 190743990 | 1376.01 | false_positive | 1.73805 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.872, NFPP 6.3e-01 |
| 206763148 | 7542.01 | false_positive | 8.94527 | no data | - | no | NODATA |
| 219164808 | 504.01 | false_positive | 1.67731 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 1.000, NFPP 2.2e-289 |
| 230386397 | 2099.01 | false_positive | 19.50787 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 1.000, NFPP 9.3e-01 |
| 233681149 | 1340.01 | false_positive | 8.58655 | search | - | no | WEAK: no flag |
| 233684822 | 1253.01 | false_positive | 4.67567 | deep | - | no | DEMOTED at deep (difference image): difference image offset 17.5" (3.94 sigma) |
| 237185205 | 1191.01 | false_positive | 15.73357 | search | - | no | WEAK: duration-vs-star |
| 284288080 | 889.01 | false_positive | 1.83485 | review | - | no | REJECTED: fitted depth only 0.0 sigma |
| 285233023 | 6298.01 | false_positive | 2.85770 | search | - | no | WEAK: no flag |
| 287474726 | 582.01 | false_positive | 3.74420 | search | - | no | WEAK: secondary,duration-vs-star |
| 299780329 | 1869.01 | false_positive | 1.60246 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.595, NFPP 1.3e-01 |
| 309257814 | 171.02 | false_positive | 1.81358 | search | - | no | not found at its period or 1/2, 2x alias |
| 312122956 | 1661.01 | false_positive | 2.04921 | search | - | no | WEAK: secondary,variable-star |
| 313761775 | 1526.01 | false_positive | 1.53098 | review | - | no | REJECTED: depth differs between sectors (p=4.2e-10) |
| 316916655 | 441.01 | false_positive | 2.87436 | search | - | no | WEAK: odd/even |
| 319968129 | 5070.01 | false_positive | 6.21699 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.156, NFPP 4.4e-02 |
| 326114850 | 1504.01 | false_positive | 1.24564 | search | - | no | WEAK: secondary |
| 326732851 | 2058.01 | false_positive | 1.51567 | search | - | no | WEAK: no flag |
| 348684813 | 2667.01 | false_positive | 7.75175 | search | - | no | not found at its period or 1/2, 2x alias |
| 354600221 | 1534.01 | false_positive | 1.41853 | search | - | no | WEAK: odd/even |
| 356235833 | 2111.01 | false_positive | 1.26805 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.999, NFPP 3.3e-01 |
| 359496368 | 1178.01 | false_positive | 2.66520 | search | - | no | WEAK: odd/even |
| 367102581 | 1522.01 | false_positive | 2.97986 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.615, NFPP 4.1e-01 |
| 373453507 | 2475.01 | false_positive | 15.79256 | search | - | no | WEAK: no flag |
| 377420580 | 1500.01 | false_positive | 1.41474 | search | - | no | WEAK: no flag |
| 377739433 | 1510.01 | false_positive | 1.23852 | search | - | no | not found at its period or 1/2, 2x alias |
| 379629854 | 4008.01 | false_positive | 2.82781 | search | - | no | WEAK: secondary |
| 383531859 | 1977.01 | false_positive | 17.06148 | search | - | no | WEAK: secondary |
| 384744828 | 4383.01 | false_positive | 3.04213 | search | - | no | WEAK: duration-vs-star |
| 386297468 | 3005.01 | false_positive | 2.09581 | search | - | no | WEAK: no flag |
| 399444057 | 4083.01 | false_positive | 2.07148 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.063, NFPP 2.8e-02 |
| 400595342 | 1034.01 | false_positive | 3.64044 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.052, NFPP 1.6e-02 |
| 417705690 | 1668.01 | false_positive | 2.36331 | review | - | no | REJECTED: transit too long for this star even for a central transit (max density x0.093 the catalogue value) |
| 420112587 | 1760.01 | false_positive | 11.06190 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.522, NFPP 5.0e-01 |
| 427279997 | 2034.01 | false_positive | 2.89453 | search | - | no | WEAK: no flag |
| 437893926 | 2771.01 | false_positive | 3.84544 | graded | BRONZE | no | CAUTION at review (catalogue rule); D3 not measured; S2 FAIL; S5 not measured; S6 not measured; S4 silver; A1 silver; A2 silver; K2 FAIL |
| 445496795 | 3644.01 | false_positive | 1.83173 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.875, NFPP 4.3e-01 |
| 461387302 | 1624.01 | false_positive | 5.80893 | search | - | no | WEAK: no flag |
| 462715015 | 5769.01 | false_positive | 1.75489 | search | - | no | not found at its period or 1/2, 2x alias |
| 467281353 | 1975.01 | false_positive | 2.83194 | search | - | no | WEAK: odd/even |
| 1979500576 | 3627.01 | false_positive | 2.63427 | no data | - | no | NODATA |
| 1003831 | 564.01 | planet | 1.65115 | graded | BRONZE | no | S5 FAIL; A1 silver; K2 FAIL |
| 6892385 | 5164.01 | planet | 8.26696 | graded | BRONZE | no | A2 silver |
| 9828416 | 2114.01 | planet | 6.20996 | graded | BRONZE | no | CAUTION at review (catalogue rule); S4 silver; A1 silver; K2 FAIL |
| 22705558 | 1699.01 | planet | 4.54701 | graded | BRONZE | no | S6 silver; A1 silver |
| 29857954 | 172.01 | planet | 9.47686 | deep | - | no | DEMOTED at deep (difference image): difference image offset 19.9" (5.9 sigma) |
| 35009898 | 654.01 | planet | 1.52756 | graded | BRONZE | no | A1 silver |
| 52204645 | 209.01 | planet | 4.37943 | graded | BRONZE | no | A1 silver |
| 53750200 | 1914.01 | planet | 4.19334 | deep | - | no | DEMOTED at deep (difference image): difference image offset 6.9" (3.64 sigma) |
| 73717937 | 819.01 | planet | 16.25468 | graded | BRONZE | no | CAUTION at review (catalogue rule); S4 silver; A1 silver; A2 silver |
| 97486178 | 2426.01 | planet | 4.08165 | graded | BRONZE | no | D3 FAIL; S5 silver; A1 silver |
| 97568467 | 2497.01 | planet | 10.65569 | graded | BRONZE | no | CAUTION at review (catalogue rule); S4 silver; A2 silver |
| 115010361 | 5163.01 | planet | 15.46587 | search | - | no | WEAK: no flag |
| 118327550 | 244.01 | planet | 7.39722 | graded | BRONZE | no | A1 silver |
| 124573851 | 669.01 | planet | 3.94514 | graded | BRONZE | no | D3 not measured; S2 FAIL; S5 not measured; A2 silver |
| 125520907 | 6019.01 | planet | 14.54786 | graded | BRONZE | no | CAUTION at review (catalogue rule); S4 silver; A2 silver |
| 130924120 | 757.01 | planet | 17.46823 | graded | BRONZE | no | A1 silver |
| 138820713 | 5730.01 | planet | 1.92712 | search | - | no | WEAK: no flag |
| 150030205 | 286.01 | planet | 4.51173 | graded | BRONZE | no | S5 silver; A1 silver; K2 FAIL |
| 154089169 | 1174.01 | planet | 8.95348 | graded | BRONZE | no | D3 not measured; S2 FAIL; S5 not measured; A1 silver; A2 silver |
| 158025009 | 1416.01 | planet | 1.06976 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.245, NFPP 2.1e-01 |
| 162922904 | 1931.01 | planet | 3.81863 | graded | BRONZE | no | CAUTION at review (catalogue rule); S5 silver; S4 silver; A1 silver |
| 166184428 | 4336.01 | planet | 16.33637 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.469, NFPP 4.5e-01 |
| 168281028 | 6269.01 | planet | 4.37446 | deep | - | no | DEMOTED at deep (difference image): difference image offset 5.0" (3.41 sigma) |
| 172518755 | 1789.01 | planet | 3.20871 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.997, NFPP 3.6e-11 |
| 174328045 | 6651.01 | planet | 5.05697 | search | - | no | WEAK: no flag |
| 186812530 | 503.01 | planet | 3.67735 | search | - | no | WEAK: no flag |
| 188589164 | 2013.01 | planet | 2.61628 | search | - | no | WEAK: no flag |
| 198153540 | 1798.01 | planet | 8.02147 | graded | BRONZE | no | A1 silver |
| 203289099 | 5111.01 | planet | 3.35572 | search | - | no | WEAK: no flag |
| 207110080 | 558.01 | planet | 14.57290 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.978, NFPP 0.0e+00 |
| 207468071 | 1836.01 | planet | 20.38078 | graded | BRONZE | no | CAUTION at review (catalogue rule); S6 not measured; S4 silver; A1 silver |
| 219015370 | 1294.01 | planet | 3.91527 | graded | BRONZE | no | CAUTION at review (catalogue rule); S4 silver; K2 FAIL |
| 220479565 | 269.01 | planet | 3.69772 | graded | BRONZE | no | A1 silver; A2 silver; K2 FAIL |
| 224225541 | 251.01 | planet | 4.93772 | search | - | no | not found at its period or 1/2, 2x alias |
| 230001847 | 2337.01 | planet | 2.99426 | search | - | no | WEAK: no flag |
| 230055368 | 5720.01 | planet | 1.43446 | search | - | no | WEAK: no flag |
| 232941965 | 5882.01 | planet | 7.14877 | graded | BRONZE | no | CAUTION at review (catalogue rule); D3 not measured; C5 silver; S4 silver |
| 233951353 | 1441.01 | planet | 22.09297 | graded | BRONZE | no | S6 not measured; A2 silver |
| 240968774 | 1467.01 | planet | 5.97114 | graded | BRONZE | no | S6 silver; A1 silver |
| 250977648 | 7490.01 | planet | 4.60809 | search | - | no | WEAK: no flag |
| 260004324 | 704.01 | planet | 3.81431 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.078, NFPP 1.6e-02 |
| 261257684 | 904.01 | planet | 10.87727 | graded | BRONZE | no | D3 not measured; S1 FAIL; S5 not measured; A1 silver; A2 silver |
| 262689575 | 5961.01 | planet | 1.61749 | graded | BRONZE | no | D3 FAIL; A1 silver |
| 263179590 | 2498.01 | planet | 3.73824 | deep | - | no | DEMOTED at deep (difference image): difference image offset 18.9" (5.52 sigma) |
| 277833995 | 5524.01 | planet | 2.29799 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.202, NFPP 4.1e-03 |
| 278415929 | 2245.01 | planet | 3.79811 | graded | BRONZE | no | S5 FAIL; A2 silver |
| 287591638 | 3585.01 | planet | 3.54108 | graded | BRONZE | yes | every criterion at top level (K1 excluded) |
| 289661991 | 3807.01 | planet | 2.89898 | graded | BRONZE | no | S4 silver; A1 silver; K2 FAIL |
| 307849973 | 4567.02 | planet | 23.54224 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.054, NFPP 8.3e-03 |
| 350293646 | 2548.02 | planet | 1.44690 | search | - | no | not found at its period or 1/2, 2x alias |
| 350814622 | 6089.01 | planet | 3.21370 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.032, NFPP 3.1e-02 |
| 362249359 | 833.01 | planet | 1.04189 | deep | - | no | DEMOTED at deep (TRICERATOPS): TRICERATOPS FPP 0.041, NFPP 4.5e-03 |
| 365733349 | 1288.01 | planet | 2.69983 | graded | BRONZE | no | S5 FAIL; A1 silver; A2 silver; K2 FAIL |
| 366631954 | 5068.01 | planet | 4.73697 | graded | BRONZE | no | D3 not measured; S2 FAIL; S5 not measured; S6 silver; A1 silver; A2 silver |
| 396562848 | 1640.01 | planet | 1.94954 | graded | BRONZE | no | D3 not measured; S2 FAIL; S5 not measured; A1 silver |
| 396740648 | 1694.01 | planet | 3.77013 | graded | BRONZE | no | A1 silver; K2 FAIL |
| 404505029 | 1842.01 | planet | 9.57395 | search | - | no | WEAK: centroid |
| 428699140 | 3082.01 | planet | 1.92680 | search | - | no | WEAK: no flag |
| 445903569 | 1994.01 | planet | 4.03372 | review | - | no | REJECTED: fitted depth only 0.0 sigma |
| 468979441 | 5493.03 | planet | 14.56433 | search | - | no | WEAK: no flag |

Signals at other periods on these stars that reach top tier (K1 excluded): 0 (not in the primary metric).


## Addendum (22:50 UTC, 2026-12-23): verdict under decision 0069
The table above prints two-sided 95% Clopper-Pearson intervals (hashed analysis script, unchanged). Decision 0069 (adopted
before this grade) judges B1 by the one-sided 95% upper bound: TFOP false positives graded top tier 0 of 60 -> upper bound
4.87% <= 5% -> **PASS** under 0069, recorded as such once this result is in the public repository (next gated export).
Confirmed planets reaching top tier: 1 of 60 (completeness is not a B1 criterion; reported).
