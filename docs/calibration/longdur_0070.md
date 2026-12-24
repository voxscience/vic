# 0070 pass mark 4: long-duration injections, detrend_biweight_adaptive off vs on

Hosts: 150; errors: 0

| Subset | n | CANDIDATE off | CANDIDATE on | on only | off only | one-sided p (decrease) | Verdict |
|---|---|---|---|---|---|---|---|
| all | 150 | 83 | 89 | 12 | 6 | 0.952 | PASS |
| T14 >= 6 h | 60 | 29 | 29 | 6 | 6 | 0.613 | PASS |

## Why injected transits were not kept (150 copies; nominal expected box SNR 20, measured SNR of found copies mostly 12-18)

| Outcome | switch off | switch on |
|---|---|---|
| CANDIDATE | 83 | 89 |
| WEAK, no flag (candidate rule: SNR/SDE) | 28 | 23 |
| Not found | 24 | 18 |
| WEAK, centroid flag | 9 | 11 |
| WEAK, variable-star flag | 3 | 5 |
| WEAK, secondary flag | 2 | 2 |
| WEAK, other flag | 1 | 2 |

Findings for other work items: (1) the SDE part of the candidate rule is the largest single loss of real-shaped signals (W2.2,
decision 0071); (2) the centroid flag fires on 6-7% of injected signals, which change only the flux, so it is responding to noise
(new A4 item: the 0066 benchmark measured it at 1.0% on confirmed planets); (3) the nominal SNR overestimates the measured one
because it assumes white noise. Biweight window chosen with the switch on: 1.0 d 68, 1.5 d 28, 0.75 d 27, 2.0 d 13, 0.5 d 8, 2.5 d 6.
