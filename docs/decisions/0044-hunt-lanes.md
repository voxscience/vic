# 0044: Hunt lanes (two hunt processes sharing the GPU)

Date: 2026-12-21. Status: live since 2026-12-21 06:19 UTC.
Target: decision 0041 T3 (5,000 stars/h, 24 h mean) with no loss of fidelity.

## Measured (P0, 2026-12-21)
Fixed replay set: 300 stars sampled from live searches since 2026-12-19 (mean 15 sectors, 6,800 archive files, cached), bench root
~/bench-root, live hunt paused during each run. Per star on the v4 code: analysis 0.70 s = GPU search 0.40 s (0.32 s
waiting on the kernel), refine 0.13, single events 0.11, vet 0.06; preparation 0.17 s already overlapped in download threads.
The hunt's one thread alternates CPU and GPU work, so each waits for the other (GPU ~13% busy on average).

| Run | Stars/h |
|---|---|
| 1 process (v4 f95f2fa), four runs | 4,557 / 4,500 / 3,763 (deep review on the GPU) / 3,176 (disturbed run, discarded) |
| 2 processes, separate databases | ~7,450 |
| 3 processes, separate databases | ~7,450 (GPU saturated) |
| 2 lanes, this decision, shared database, two runs | 5,684 / 5,654 |
| Preparation in a process pool (P1) | no gain (not on the critical path); kept off |

## Rule
`ops.toml [hunt] lanes = 2`. Lane k searches only stars with tic % lanes == k, in its own process with its own GPU context, planner,
downloads and LEO pool (leo_procs split between lanes). Lane 0 is the supervised worker: it holds the job lease and heartbeat,
starts the other lanes and watches them; a lane that ends on its own stops every lane with its exit code, so the supervisor
restarts the hunt as before. Each lane re-queues only its own claims. lanes = 1 is the v3 hunt.

## Fidelity
No science code changes (analysis gets timers only). Equivalence on the replay set: same 425 signals, same kinds, verdicts and
flags; numbers equal except 1-2 WEAK signals whose period flips between near-equal peaks, which flip the same way between two runs
of unchanged code (GPU float sums are not deterministic). Unit tests 126 (new: tests/test_hunt_lanes.py).

## Risks watched
Archive load rises with speed (v2 ran 6,300/h against MAST); the hunt already backs off on network errors. A regression gate
running next to the live hunt cut live output ~20x (2026-12-21 03:21-03:58 UTC): schedule gates, do not overlap them casually.
