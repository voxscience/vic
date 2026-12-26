# 0111: the 0107 relaxations apply only to signals with at least 4 transits; 2-3 transit signals keep the 0085 LEO gate

Date: 2026-12-25 (UTC 04:43). Status: PROPOSED.

## Why (evidence that refutes part of 0107's basis)
The v5.2 combined gate (4f5bb0f, docs/gate/20261225T0144Z-4f5bb0fc5988.md) FAILED on escapes: 8 CANDIDATEs in scrambled copies
(baseline 0, allowed 2; v5.1 gate: 1). All 8: periods 27-89 d, **2-3 transits**, red SNR 8.2-15.0 (one at 32.0), on 4 stars
(TIC 9725627 four times). Replay of the 8 copies with each v5.2 switch off (scratch replay, release-candidate code):
| Configuration | CANDIDATEs in the 8 copies | LEO tests that fired |
|---|---|---|
| v5.2 (0100, 0107, 0108) | 8 | invalid_transits on all 8; also chases, chi, single_event on some |
| without 0107 | 1 (TIC 171160885, SNR 32 > 20: passes under 0085 too; the v5.1 gate's one escape) | - |
| without 0108 (ii) or without 0100 | 8 | as above |
0107 assumed (a) FA:invalid_transits never stops a noise signal that another test does not also stop, and (b) no noise signal
above red SNR 13.3. Both came from 3,000 fresh-noise copies; the gate's benchmark copies refute both: on TIC 9725627 invalid_transits
is the only test that fires (SNR 12.8-13.7), and TIC 188768068's copy reaches SNR 15.0 (invalid_transits, chi). These are
coincidences of 2-3 single events from different sectors, the case that a transit-validity test exists for. LEO-Vetter itself is
characterised as most reliable with >= 5 transits (Kunimoto et al. 2025; research note Vic B2 measurement robustness).

## Rule
As 0107 when the signal has >= 4 transits (ntr from vet). With <= 3 transits, for 8 < SNR_red <= 20: the 0085 rule (no LEO FA test
fires, ignoring FA:chases). Above 20 unchanged (0108 ii: FA:unphysical_duration). 4 = one more than the largest transit count among
the gate escapes (3); D1's detection population starts at 4 transits and its vetting population at 5, so D1 is unaffected.

## Development preview (development half of the 0100 run only; offline, feature-store transit counts)
| Rule | TFOP FPs reaching CANDIDATE | CP/KP reaching CANDIDATE | A4 total loss (upper) | A3 strong, no cause |
|---|---|---|---|---|
| v5.2 as gated (0107) | 298 | 868 | 3.85% (5.07%) | 0 |
| 0111 (>= 4 transits) | 297 | 864 | 4.29% (5.57%) | 0 |
| 0107 removed | 294 | 863 | 4.40% (5.69%) | 0 |
Expected cost: A4 on the whole population will probably exceed its 5% upper-bound mark (0091, marked REVISIT). That is reported,
not worked around: the null-copy false-alarm rate (8 per 485 scrambled copies, ~1.6% of stars) would add thousands of false
CANDIDATEs to a million-star hunt.

## Pass marks
1. Replay of the 8 gate escape copies with 0111 on: at most the 1 escape that 0085 also passes.
2. Holdout (read once for this decision, tools/v52_eval-style offline grade on the full 0100 run): TFOP FP rise not significant
   (McNemar p >= 0.05) against the 0100 run; CP/KP, A2, A3 and A4 reported.
3. Combined gate on the new release candidate (escapes within the 0011 tolerance), then A5 on that candidate.

## Holdout result (04:46 UTC; read once, tools/eval_0111.py on the full 0100 run; output sha256 bf557e2df7c3f7e9)
| Part | TFOP FPs reaching CANDIDATE | CP/KP reaching CANDIDATE | A2 | A4 total loss (upper) | A3 strong, no cause |
|---|---|---|---|---|---|
| holdout (397 CP/KP, 315 FP) | 144 -> 122 (+1, -23); p_rise 1.0 | 373 -> 374 (+1, -0) | 0 | 18/397 = 4.53% (6.65%) | 0 |
| whole population | 470 -> 419 (+5, -56) | 1,237 -> 1,238 (+2, -1: TOI-2202.01) | 0 | 57/1,306 = 4.36% (**5.41%**) | 0 |
Mark 2 PASS. A4's mark (upper bound <= 5%, 0091) is NOT met under 0111: A4 will be recorded FAIL on the release (it passed with
no margin, 4.99%, under 0107). Transit counts in this offline grade come from the feature store; the pipeline uses vet's count.
Mark 1 (replay of the 8 gate escape copies, release-candidate code with leo_gate_0111 on): 8 -> 1 CANDIDATE; the one left is TIC
171160885 (SNR 32, above 20), which 0085 also passes and which was the v5.1 gate's single escape. PASS.
