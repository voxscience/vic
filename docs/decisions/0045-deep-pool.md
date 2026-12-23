# 0045: Deep checks in a process pool

Date: 2026-12-21. Status: proposed.
only by missing data) by clearing the deep-check backlog; no change to any check.

## Why
Since the hunt lanes (0044) the hunt shortlists leads faster than the serial deep worker checks them: 131 new SHORTLIST leads
in 15 h, one deep run ~14 h. Each lead is independent (ExoFOP lookup, verification, TRICERATOPS subprocess).

## Rule
`ops.toml [deep] workers = 2`: deep.run checks that many leads at a time, each in its own spawned process (verification uses
module state and matplotlib, so threads are not safe). The parent writes every result exactly as before. Leads are taken new
first (SHORTLIST/UPDATE before daily INCOMPLETE retries), strongest SNR first. workers = 1 is the old serial loop. Pool
processes are always joined or terminated on exit. Two at a time, not more: TRICERATOPS is memory heavy (out-of-memory aborts
seen while 9 GB were held by stray processes).

## Fidelity
run_one is unchanged; only the order and concurrency differ. Test: tests/test_deep_pool.py (serial and pooled outcomes
identical, no process left). Unit tests 127.
