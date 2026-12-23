# Full-frame difference images: validation

tools/ffi_validate.py on 90 reviewed stars and 90 TFOP false positives. Limits chosen on the stars with even TIC ids: quality at least 0.7, fitted flux at least 0 sigma. The table is for the odd ones.

| test | usable | correct among usable | inconclusive or no data |
|---|---|---|---|
| transits injected at the target come back on target | 84 | 80 of 84 (95%) | 42 |
| full-frame and target-pixel verdicts agree | 21 | 20 of 21 (95%) | 21 |
| TFOP false positives on a neighbour are off target | 46 | 26 of 46 (57%) | 5 |

A neighbour closer than 15" to the target cannot be told apart by this rule, so some TFOP false positives must pass.

## Current leads that are off target

Signals in the outbox or marked STRONG, and every other reviewed signal of the sample, whose full-frame image is off target.

| TIC | status | offset " (full frame) | quality | flux sigma | target pixels | v2 offset " (sigma) |
|---|---|---|---|---|---|---|
| 38711015 | DEMOTED | 34 | 0.88 | 22 | INCONCLUSIVE | None (None) |
| 53744148 | DEMOTED | 53 | 1.00 | 67 | OFF_TARGET 53 | None (None) |
| 69167036 | DEMOTED | 43 | 1.00 | 93 | OFF_TARGET 43 | None (None) |
| 74792657 | DEMOTED | 43 | 0.97 | 44 | OFF_TARGET 44 | None (None) |
| 138040972 | DEMOTED | 31 | 0.87 | 17 | OFF_TARGET 34 | None (None) |
| 153597831 | DEMOTED | 29 | 0.97 | 16 | OFF_TARGET 27 | 17.0 (3.02) |
| 172308091 | DEMOTED | 17 | 0.96 | 22 | OFF_TARGET 16 | None (None) |
| 194869820 | DEMOTED | 40 | 0.91 | 61 | OFF_TARGET 40 | None (None) |
| 238129783 | DEMOTED | 15 | 0.84 | 8 | ON_TARGET 15 | None (None) |
| 278866453 | DEMOTED | 53 | 0.99 | 23 | INCONCLUSIVE | None (None) |
| 325058773 | DEMOTED | 30 | 0.91 | 11 | OFF_TARGET 30 | None (None) |
| 385934055 | DEMOTED | 29 | 0.82 | 11 | INCONCLUSIVE | None (None) |
| 438741113 | DEMOTED | 36 | 0.87 | 8 | OFF_TARGET 41 | None (None) |
| 458302199 | DEMOTED | 31 | 0.84 | 13 | OFF_TARGET 31 | 11.3 (2.64) |
| 915110182 | DEMOTED | 27 | 0.75 | 14 | OFF_TARGET 28 | None (None) |
| 82452140 | OUTBOX | 18 | 0.87 | 5 | OFF_TARGET 19 | None (None) |
| 96025853 | OUTBOX | 20 | 0.86 | 11 | OFF_TARGET 21 | None (None) |
| 329262690 | OUTBOX | 31 | 0.99 | 60 | OFF_TARGET 32 | None (None) |
| 423021847 | OUTBOX | 26 | 0.89 | 10 | INCONCLUSIVE | None (None) |
| 445837596 | OUTBOX | 16 | 0.72 | 6 | ON_TARGET 14 | None (None) |
| 20627022 | STRONG | 40 | 0.96 | 31 | OFF_TARGET 40 | None (None) |

## A source outside the fit window that dims with the signal in two or more sectors

A warning only. It appears for 1 of 90 signals at the real epochs, and for 1 stars at the shifted epochs of the injections, where it can only be chance.

- TIC 470984719 (OUTBOX)
