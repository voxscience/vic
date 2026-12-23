# 0025-0027 Phase 4: extra scores, shadow only

Date: 2026-12-15 (UTC). Status: proposed.

## 0025 ExoMiner++ lookup

Source: Valizadegan et al. 2025, Zenodo record 15466292, CC BY 4.0. Scores of SPOC 2-minute TCEs, sectors 1-67.
`vic/scores.py` matches period (0.3%) and transit time (one duration) and stores the score in the table `scores`.

| Objects matched | Number | Score above 0.5 |
|---|---|---|
| Benchmark TOIs listed as KP or CP | 48 | 43 (90%) |
| Our KNOWN signals, catalogued eclipsing binaries | 853 | 2 (0.2%) |
| Our CANDIDATEs | 435 | about 5% |
| Our outbox leads | 7 of 37 | 1 |

Part of the KP, CP and binary objects were in its training set, so those shares are flattering.

Outbox leads by score: 20627022 0.000, 308096030 0.001, 259791932 0.009, 96025853 0.010, 470984719 0.037, 422771673 0.060,
149302744 0.617. Three of them (20627022, 96025853, 470984719) were already off target in decision 0016, by an independent test.

Limits: the score belongs to SPOC's own light curve of the matched sectors, often fewer than ours. A low score on a weak TCE is not proof.

## 0026 RAVEN

Left out (2026-12-15). The repository (github.com/ahadjigeorghiou/RAVEN-Pipeline) has no licence, and its pickled model files can execute
code when loaded. To be reopened only with the authors' permission and models in a safe format.

## 0027 Own model

`tools/own_model.py`: gradient-boosted trees (scikit-learn, in the TRICERATOPS environment) on the stored TCE numbers and LEO metrics.
Trained on injected planets against scrambled and inverted copies. One star is in one fold only; calibration uses held-out folds.

First result, PRELIMINARY (501 planets on 81 stars, 238 false alarms on only 26 stars), on stars the model had not seen:

| Rule | Injected planets kept | False alarms accepted |
|---|---|---|
| CANDIDATE rule now | 59.5% | 0 of 238 |
| Model, limit at no false alarm | 92.8% | 0 of 238 |
| Model, calibrated 0.5 | 97.0% | 8.0% |

The planets here are only those the search found at the right period. The limit was read from the same held-out scores that it is judged on,
so 92.8% is optimistic.

The model does not know eclipsing binaries: 206 catalogued ones got a median score of 1.0. It can only replace false-alarm tests, never
the astrophysical ones.
