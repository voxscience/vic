# 0043 Rule C for v4: stop the search where rule C itself stops

Date: 2026-12-21 (UTC).
Status: PROPOSED. Limits and selection below written and committed before any rule was compared. Serves decision 0041 T3

## Cause of the cost (found before measuring rules)
With `pink_sde_gate` on, `analyze.py` drops the SDE stop of the iterative search (`sde_spec < SDE_THRESHOLD` no longer breaks),
so each star is searched again (one GPU BLS pass, refine, vet) until the BLS spectrum SNR falls below 7. Live hunt, signals per star:
0.15-0.40 before 4bb4c8a, 1.28-1.98 after; the BLS passes per star roughly double, matching 1.22 against 0.57 s per star.
Rule C itself needs SDE >= 8 for a CANDIDATE unless red-noise SNR > 30, so most of the extra passes cannot give a CANDIDATE.

## Candidate rules (fixed now; `tools/rule_c_stop_sim.py`)
CANDIDATE rule unchanged (rule C); only the stopping rule changes:
1. stop at SDE < 10 (the old stop), 2. SDE < 8, 3. SDE < 7, 4. SDE < 6 (all before the fit),
5. stop after the fit when SDE < 8 and red-noise SNR <= 30.

## Data and selection (fixed now)
Stored TCEs of the live truth campaign searched by 4bb4c8a (rule C on), live DB, read-only. Exact re-scoring: ranks before a stop are
unchanged; a CANDIDATE demoted by a later repeat that is no longer searched counts as CANDIDATE again.
- Choice half: copies stored before 2026-12-19T00:00Z. Among rules meeting limits 1-3 there, choose the fewest BLS passes per copy.
- Held-out half: copies stored from 2026-12-19T00:00Z. Only the chosen rule is evaluated there, once.

## Pass limits (held-out half, against live rule C on the same copies)
1. Sensitivity: injected planets recovered as CANDIDATE, expected SNR >= 9 and separately >= 30: each no lower than live minus
   2 sigma (binomial, sqrt(p(1-p)/n) of the live value).
2. Scrambled escapes per 1,000 copies: no more than live rule C, and at most 0.76 (the v3 figure without rule C).
3. BLS passes per copy: at most 0.60 x live rule C.
4. Then, before going live: the regression gate (tools/gate.py) on the exact commit, measured s/star on the gate's stars at most
   0.75 x the live release, known TOIs not worse than the gate tolerance.
If the chosen rule fails 1-3 on the held-out half, it is not adopted and this record says so.

## Result on the choice half (2026-12-21): no rule meets the limits; nothing chosen, held-out half not opened

Copies before 2026-12-19T00:00Z (1,288 copies without a time are in neither half): 5,200 injected, 23,230 scrambled, 935 inverted;
1,925 injections with expected SNR >= 9 (1,135 >= 30).

| Stopping rule | C (SNR >= 9) | Strong (>= 30) | Scrambled escapes | Per 1,000 (95%) | BLS passes / copy | Fits / copy |
|---|---|---|---|---|---|---|
| live rule C (no SDE stop) | 0.629 | 0.796 | 7 on 3 stars | 0.30 (0.12-0.62) | 2.31 | 1.31 |
| 1. SDE < 10 | 0.435 | 0.530 | 0 | 0.00 (0-0.16) | 1.09 | 0.09 |
| 2. SDE < 8 | 0.528 | 0.634 | 2 | 0.09 (0.01-0.31) | 1.13 | 0.13 |
| 3. SDE < 7 | 0.556 | 0.682 | 2 | 0.09 (0.01-0.31) | 1.17 | 0.17 |
| 4. SDE < 6 | 0.585 | 0.730 | 3 | 0.13 (0.03-0.38) | 1.25 | 0.25 |
| 5. SDE < 8 after the fit unless red-noise SNR > 30 | 0.625 | 0.794 | 7 on 3 stars | 0.30 (0.12-0.62) | 1.58 | 0.58 |

Limit-1 floors: C 0.607, strong 0.772. Rules 1-4 fail limit 1: many injected planets are found only after a low-SDE peak earlier
in the same star. Rule 5 passes limits 1 and 2 but fails limit 3 (1.58 / 2.31 = 0.68 > 0.60). By the protocol, 0043 adopts nothing.
Rule 5 suggested itself from this data, so it may only be proposed again with new limits on data it has not seen.

Side finding: on the live campaign rule C's scrambled escapes are 0.30 per 1,000 (choice half), far below the 1.33-1.42 quoted in F3,
which came from earlier trial batches. The reliability cost of rule C is not visible in its own live truth data.

## Speed without changing any result: faster refine (2026-12-21)

Profile, 25 stars from the live hunt of 2026-12-20, rule C on, GPU shared with the hunt and the D3 tests: BLS search 45% (0.19 s per
pass, 2.0 passes per star), `vet.refine` 37% (0.30 s per call, CPU, in the hunt's single Python process), vet 2%, preparation 1%.
`refine` ran 1,386 box fits over the whole light curve per signal. It now computes the phase once per trial period and epoch and sums
only points that can fall inside the longest trial duration: the same fits on the same elements in the same order, so the same numbers.
- tests/test_refine_fast.py: equal to `refine_reference` (the v3 code) on 18 synthetic light curves, bit for bit; 6.7x faster at
  20,000 points, 9.7x at 80,000.
- On the 25 real stars: every period, epoch, duration, SNR, red-noise SNR, verdict and flag equal. SDE differs in the 6th digit, as it
  does between two runs of the v3 code itself (GPU float sums are not deterministic).
- Search time per star 0.83-0.90 s (v3) against 0.59-0.66 s (fast), shared GPU. Unit tests: 124 passed.
A speed change with no result change needs only the regression gate (every number equal within its tolerance) and a measured speed.

## Gate (prepared, not run)
`/var/lib/vic/scoreboard/gate-0043.sh`: tools/gate.py on this worktree, with the live switches (`pink_sde_gate`, `transit_safe_filter`)
as trial switches, in a copy of the trial root (`/var/lib/vic-trial-v4rulec`). The live release's gate took 155 minutes,
1.393 s per search (20261217T1351Z-4bb4c8ae3dbe); expect about 2-2.5 h. Pass: every gate check within tolerance, and at most
1.04 s per search on an unshared GPU.

## Gate result (2026-12-21)
Gate 20261221T0321Z-f95f2fa3e06f on the v4 integration commit f95f2fa (live switches in its config; includes 0042, the v4-ops fixes
and this refine): **PASSED**. Every science number equals the 0042 gate on the live release: known-TOI review 148/168, completeness
(SNR >= 9) 0.585, escapes 2 (baseline 2), known found 195, kept 149, inverted copies 0 false CANDIDATEs, scrambled 1 in 97.
Speed: 0.573 s per search over 1,288 searches (limit 1.04; live release 1.393 unshared, 1.583 in the 0042 gate), whole gate 39 min,
on a GPU shared with the live hunt. Report: ~/m3/gate-v4.out; record trial-root-v4/state/gate/20261221T0321Z-f95f2fa3e06f.json.
Release: f95f2fa (docs-only commits after it change nothing gated).
