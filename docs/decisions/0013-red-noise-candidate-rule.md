# 0013 Red-noise SNR in the CANDIDATE rule

Date: 2026-12-15 (UTC). Status: rule C.

## Problem

A CANDIDATE needs SNR >= 9 and SDE >= 10. Decision 0004 found that the SDE limit loses strong signals with sparse coverage. The plan was
one limit instead: red-noise SNR (Pont et al. 2006) > 9, or SDE >= 7.

## Measured

Trial run 20261215T0637Z (33d2ed3): 188 injections with expected SNR >= 9, 483 scrambled copies. Every rule is applied to the same
signals (`tools/candidate_rules.py`).

| Rule | Planets kept | C | Scrambled escapes | Per 1,000 copies (1 sigma) | Inverted |
|---|---|---|---|---|---|
| SNR >= 9 and SDE >= 10 (live) | 83 | 0.441 | 2 | 4.1 (1.5-9.6) | 0 |
| red-noise SNR > 9 | 112 | 0.596 | 17 | 35.2 (26.7-46.0) | 1 |
| red-noise SNR > 9 or SDE >= 7 (the plan) | 121 | 0.644 | 49 | 101.4 (87.0-118.1) | 6 |
| red-noise SNR > 9 and SDE >= 8, or red-noise SNR > 30 | 101 | 0.537 | 2 | 4.1 (1.5-9.6) | 0 |

- The trial gate itself used the second rule. It was stopped by mistake during its known-planet part (145 of the 210 TOI stars), so it
  has no final report. Its injections, scrambles and inversions are complete.
- The plan's rule fails: 25 times the false alarms of the live rule.
- The last rule (`pink_sde_gate`) was the best of 13 compared on this same data. Its gain is therefore optimistic until it is
  repeated on stars that did not choose it.

## Open

1. Trial gate of the last rule together with 0012 and 0015.
2. `tools/trial_campaign.py`: injections and scrambles on stars that no gate uses.

## Recommendation

Reject the plan's rule. Decide on `pink_sde_gate` after both open results.

## Combined trial gate (2026-12-15, commit 2bca8dd, with 0012, 0013 and 0015 on): passed

| Measure | Live rules | Trial |
|---|---|---|
| Injected planets recovered, expected SNR 9 and up | 0.44 | 0.59 |
| Known TOIs found, of 210 | 168 | 195 |
| Known TOIs kept as CANDIDATE | 125 | 157 |
| CANDIDATEs in scrambled and inverted copies | 2 | 2 |
| GOLD, SILVER | 1, 24 | 1, 24 |

Report: `docs/gate/20261215T1456Z-2bca8ddb373d-trial-fpp_tier_only-pink_sde_gate-transit_safe_filter.md`. The SDE limit of `pink_sde_gate` was chosen on these stars, so it still has to pass on fresh ones.

## First batch of fresh stars (2026-12-15): more planets, but also more false alarms

`tools/trial_campaign.py`, 305 stars that no gate uses, with 0012 and 0013 on, against the live campaign's own results on the same copies:

| | Live rules | New rules |
|---|---|---|
| Injected planets recovered, expected SNR 9 and up (421) | 164 | 256 (95 gained, 3 lost) |
| CANDIDATEs in 2,303 scrambled copies | 1 | 4, on 3 stars |

No limit was written down before this run. The gate's own tolerance (live + 2 sqrt(live)) would allow 3, so this is not a pass. Of the same signals, rule B below
keeps 262 planets of 442 against 276 for rule A, with 3 false alarms against 4 (`tools/candidate_rules.py`).

## Second batch: limits set before the run

Written before the first star of the batch. Only stars finished after 2026-12-15T21:20:00Z count.

- **Rule A** (`pink_sde_gate` as it is): red-noise SNR > 9 and SDE >= 8, or red-noise SNR > 30.
- **Rule B** (stricter): SNR >= 9 and SDE >= 10, or red-noise SNR > 30.
- A rule passes if, on copies that the live campaign has searched too, it recovers more injected planets than the live rules (expected SNR 9 and up) and
  its CANDIDATEs in scrambled copies number at most live + 2 sqrt(max(live, 1)).
- If A passes, A is proposed. If only B passes, B is proposed. If neither passes, 0013 is rejected and 0012 is judged alone.

## Second batch (2026-12-16): neither rule passes

651 stars finished between 21:20 and 00:16 UTC; 5,082 scrambled copies and 959 injections (expected SNR 9 and up) that the live campaign searched too (`tools/fresh_compare.py`).

| | Live | Rule A | Rule B | 0012 alone (old limits) |
|---|---|---|---|---|
| Planets recovered | 376 | 605 (as run) | 565 | 420 |
| False CANDIDATEs (limit 2) | 0 | 3 | 3 | 3 |

By the rule written before the run, 0013 is rejected in this form, and 0012 alone is over the limit too.

A third batch (scrambles only, started from `~/scoreboard/batch3.sh` by another session; same code and switches; no pass limit) adds 11,963 copies. Over all 19,703 copies
rule A as run gives 32 CANDIDATEs on 16 stars, 1.62 per 1,000 (95%: 1.11-2.29). Live: 4 in 20,312, 0.20 (0.05-0.50).

17 of the 32 come from three stars (TIC 262734863, 298785399, 70525154): periods 0.5-0.7 d, durations of 6.7-8.4 h, half the period, SDE 2-6, red-noise SNR
above 30. The branch "red-noise SNR > 30" has no SDE limit and nothing rejects a dip that fills half the orbit. A repaired rule needs a limit on duration / period,
and a new batch with its limit set beforehand, because this one suggested the repair.

## Rule C and the fourth batch: limits set before the run

Written 2026-12-16 15:03 UTC, before the first star of the batch. `tools/rule_repair.py` chose the rule on batches 1-3 (19,703 scrambled copies; 1,442 injections
with expected SNR 9 and up), so those batches cannot prove it:

| Rule | Planets | False CANDIDATEs | Per 1,000 |
|---|---|---|---|
| Old limits with 0012 | 635 | 16 | 0.81 |
| Rule A | 905 | 32 | 1.62 |
| Rule A, duration/period <= 0.15 | 904 | 13 | 0.66 |
| **Rule C**: the same, red-noise SNR > 10.5 instead of 9 | 863 | 6 | 0.30 |

Only stars finished after this commit count, run with `transit_safe_filter` and `pink_sde_gate` (now rule C), 4 injections and 12 scrambles per star.
Rule C passes if all three hold, with at least 8,000 scrambled copies:

1. More injected planets than the live rules on the copies that the live campaign has searched too (expected SNR 9 and up).
2. False CANDIDATEs on those copies at most live + 2 sqrt(max(live, 1)).
3. False CANDIDATEs in all scrambled copies of the batch at most 0.5 per 1,000, the upper end of the live rate's 95% range.

If it fails, 0013 is closed.
