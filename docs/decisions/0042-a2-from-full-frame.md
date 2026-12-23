# 0042 A2 from the full-frame difference image when the 2-minute one cannot decide

Date: 2026-12-21 (UTC).
gates still required). Status: PROPOSED; pass limits below written before the agreement results were seen.
Serves decision 0041 T1/T2: A2 is missing on 138 of 160 outbox packages; 3 SILVER lack only A2.

## Findings (2026-12-20/21)
- The 2-minute difference image (verify.diff_image) cannot locate 80 packages ("too weak per sector") and has no image for 58.
- The 0016 shadow worker masked other signals on the star, including re-detections of the same signal, which removed the target's
  own transits: NO_DATA. With same-period signals (and 1/2, 2x, 1/3, 3x aliases) left unmasked, the three SILVER that lack only A2
  came back ON_TARGET (TIC 353855214 23.172 d, two packages; TIC 306990399 13.375 d), offsets 6.0-6.2", quality 0.77-0.84.
  Fix belongs in vic/ffi_diff.py / review.py shadow call (this branch).
- 0016 validation (docs/ops/ffi_validation.md): injected on-target transits back on target 80 of 84; full-frame and target-pixel
  verdicts agree 20 of 21; neighbour eclipses within 15" cannot be told apart (TRICERATOPS, A1, covers nearby stars).

## Proposed rule (tools/evidence_standard.py, A2 gold only; SILVER level unchanged)
A2 is gold when the 2-minute test passes as today, OR when the 2-minute test gave no offset (diff_sigma unmeasured) AND the full-frame
test (ffi_diff, source 'signal', newest row, run with same-period signals unmasked) is ON_TARGET, its decisive sector has
quality >= 0.7, no sector of that row votes OFF_TARGET, the far-source warning is off and the ghost flag is off.
A 2-minute result of more than 3 sigma always wins (never overridden by full-frame).

## Pass limits (written 2026-12-21 before the results)
1. Agreement on the 22 packages that have a 2-minute A2 (all on target at <= 3 sigma): among those where full-frame decides,
   ON / (ON + OFF) >= 0.9, and OFF_TARGET on at most 1 package overall.
2. No current GOLD changes tier downward.
3. Regression gate (tools/gate.py) on the exact commit passes; the search is not touched, so every number must equal the baseline.
If any limit fails the rule stays off and this record says so.
