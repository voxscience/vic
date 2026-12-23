# Vic architecture review (2026-12-22): from long jobs to small, retryable units

## What we measured (live, 03:00 UTC 2026-12-22)
| Resource / job | Now |
|---|---|
| Hunt (2 lanes) | 9,000-15,000 stars/h; target 5,000 met |
| Deep run (one process works the whole queue) | mean 271 min, max 1,115 min; 4 of 13 runs since 19 Dec ended not ok |
| Deep backlog | ~200 leads (SHORTLIST 142, UPDATE 13, INCOMPLETE 49) |
| Deep failures | TESScut download timeouts (10) leave leads INCOMPLETE until the daily retry |
| Review | serial loop; a Gaia outage stalled all of it for hours (fixed by 0050) |
| D3 (fap_star) | 400 null searches in one sequential process, 1-30 min per star |
| Regression gate | one 50-90 min process; one slow external service stalls all of it |
| Tier scoring, K1, A2, D3 for new packages | hourly cron (added 2026-12-22) |
| TRICERATOPS inputs | TESScut cutouts cached (1,351 files); Gaia background cached per star (first run of a new star needs Gaia) |
| Other deep failures (last day) | IndexError inside tools/fpp.py on 4 stars: to investigate |

## What the TESS pipelines do
- MIT QLP: light curves are extracted and detrended one TESS orbit at a time and stitched afterwards; the transit search moved to the
  GPU (cuvarbase BLS, ~40x faster, a sector in about a day). Small units, compute on the GPU, products saved between stages.
- NASA SPOC (Kepler heritage) runs on the Pleiades supercomputer as many independent tasks per sector, with products saved per
  stage so a failed piece is rerun alone.
- Workflow-resilience literature: saving each task's output (checkpointing) means a failure only costs that task; the chance a run
  fails grows with its length and with the number of tasks running at once, so long monolithic jobs are the worst case.

## Principles for Vic
1. Unit of work = one star, one signal or one check (minutes, not hours). Each unit writes its result atomically and is idempotent:
   running it twice gives the same row.
2. One task table with leases (like targets for the hunt): kind, key, priority, state, tries, not_before, error. A worker that dies
   loses only its unit; the lease expires and another worker takes it.
3. Downloads are separate units from computation. Archive files (light curves, TESScut cutouts, ExoFOP, Gaia answers) are fetched by
   network tasks into the file cache; compute tasks only read the cache, so they never fail on the network and retries are cheap.
4. Concurrency is set per resource, not per stage: GPU slots, a memory budget for TRICERATOPS (the scarce resource here), and per-service network slots with a
   circuit breaker each (MAST, TESScut, ExoFOP, Gaia, NASA archive). One flaky service only stops its own tasks.
5. Dependencies, not schedules: a candidate's checks (ExoFOP, difference images, TRICERATOPS, full-frame image, D3, K1) start as
   soon as their inputs exist, in parallel, and the tier is rescored when the last one lands. Promising candidates first.
6. Fidelity by construction: splitting never changes a result (fixed seeds, same code); every split is verified once against the
   unsplit run before it replaces it, and goes through the regression gate.

## Plan (each step: decision record, identical-result check, regression gate)
| Step | Change | Expected effect |
|---|---|---|
| P1 | D3 split into chunks of nulls run in parallel processes (same seeds, same 400 nulls) | D3 per star 4-6x faster; first pilot of the pattern |
| P2 | Deep split into per-check tasks (exofop, verify, TRICERATOPS, full-frame diff) with TESScut/LC prefetch. The cheap, network-bound checks run many at once; TRICERATOPS runs under a memory budget (1-2 at a time), so it no longer shares a slot with downloads | backlog of ~200 cleared much faster; TESScut timeouts retried per unit; fewer out-of-memory aborts |
| P3 | Task table + resource slots + per-service breakers; hourly cron jobs (K1, A2, D3, rescore) become tasks triggered by new packages | GOLD candidates fully measured within an hour of shortlisting |
| P4 | Gate sharded and resumable: unit tests, 168 reviews (12 at a time), 100 truth-set stars across GPU lanes; a failed shard reruns alone | gate 50-90 min -> ~15-20 min; no single slow service stalls it |
| P5 | Hunt lane count from GPU/CPU headroom (bench: 3 processes 7,450/h vs 2 lanes 5,650/h; DB contention is the limit) | only if speed falls below target |

## Status (2026-12-23 00:40 UTC)
| Step | State |
|---|---|
| P1 | Live (0051, release 4236046) |
| P2 | Step 1 built (0057): TRICERATOPS memory slots, stage-1 checkpoint, per-stage timings, workers 3. Next: download/TESScut prefetch as its own task, sized from the new timings |
| P3 | Not started. Interim: dashboard rescore every 5 minutes (cron) |
| P4 | Step 1 built (0056): Gaia circuit breaker, DR3 answer cache, untimed gate steps side by side (measured: Gaia waits were 135 of 151 gate minutes). Next: resumable review shards |
| P5 | Not needed (24 h mean about 9,800 stars/h, target 5,000) |
