# 0016 Difference images from full-frame cutouts

Date: 2026-12-15 (UTC). Status: proposed.

## Why

The v2 centroid (`verify.diff_image`) measures only the 3 x 3 pixels around the target, so it cannot see a source more than about a
pixel away. It also needs a 2-minute pixel file.

No CANDIDATE today rests on full-frame data alone, because every star in the queue has at least one 2-minute sector. The check
therefore runs on every CANDIDATE that the review has not rejected, full-frame-only signals first.

## Method (`vic/ffi_diff.py`)

- TESScut, 21 x 21 px, the 5 most recent sectors with a usable transit. Times are corrected to the target.
- Each transit: mean of both sides minus the mean inside. Average over the cleanest transits of a sector.
- The measured TESS PRF is fitted within 5 px of the target. Quality is the correlation of the fit with the image.
- Off target: more than 15" away, quality at least 0.7, and the target itself constant when both sources are fitted together.
- Stored beside it: core-halo ghost test, 3 x 3 against ring depth, a warning when a source further out dims with the signal, and the
  multi-sector offsets of the SPOC report when SPOC has a TCE at the same period (below 7.5" not significant).

Differences from the plan: the transit-diffImage package is not used. It is GPL, runs shell commands, and in the version read here
(2b13199) it uses only the last of five PRF columns. The same method is written here with the full PRF grid. The quality limit is
0.7, not 0.3: at 0.3, with the single-source fit, 36 of 144 on-target injections on the calibration half came back off target.

## Validation

See docs/ops/ffi_validation.md. Limits were chosen on half of the stars; these are the numbers of the other half:

- Transits injected at the target come back on target: 80 of 84 (95%); 42 more were too faint to decide.
- Full-frame and target-pixel verdicts agree: 20 of 21. Both use the same exposures, so this tests the method, not the sky.
- TOIs retired as a neighbour's eclipse are off target: 26 of 46 (57%). Most of the rest lie within 15", where the rule
  cannot tell two stars apart. This target of the plan (known off-target signals fail) is therefore only partly met.

## Leads that look off target

| TIC | Status | Finding |
|---|---|---|
| 470984719 | OUTBOX, SILVER | a brighter star 130-140" away dims with the signal in both sectors |
| 423021847 | OUTBOX | 18-26" in all five sectors |
| 96025853 | OUTBOX | 21-27" in four of seven measurements; the others show an unrelated variable star |
| 82452140 | OUTBOX, SILVER | 15-21" in 8 of 10 measurements, each faint |
| 20627022 | STRONG | 39-40" in sectors 39 and 103 |
| 329262690 | OUTBOX | 31" in sector 104; no signal at the target in the other sectors |
| 445837596 | OUTBOX | 14-16" in the best sectors, 5" in others: at the limit, undecided |

## Recommendation

Use it as a warning at once, and hold these leads. Let it reject a signal only when two sectors agree, because alone it would lose
about 5% of real on-target signals.
