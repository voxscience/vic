# 0051: D3 nulls split over processes

Date: 2026-12-22. Status: proposed.
Same method, same 400 null copies, same seeds; only the work is spread.

## Rule
tools/fap_star.py with FAP_WORKERS=n (n > 1) sends the star's light curves once to n spawned processes and gives each a chunk of
scramble numbers k; results are collected in k order, so the null table is the serial one. FAP_WORKERS unset or 1 = serial loop.

## Check (live data, GPU shared with two hunt lanes and a gate)
| Star | Serial | Parallel | Null table |
|---|---|---|---|
| TIC 230227930 (8 sectors) | 65 s | 42 s (4 processes) | byte-identical, FAP 0.0025 both |
| TIC 275509464 (heavy) | 8.2 min | 2.5 min (6 processes) | byte-identical |
