# 0011 Measurement v3, the VETTED tier and the v3 operations platform

Date: 2026-12-15 (UTC). Status: proposed.

No detection or vetting threshold changes here. What changes is how the pipeline is measured and how it is run.

## Why

- v2 called an injection recovered when the period agreed within a fixed tolerance or was an alias. That hides misses and
  credits aliases. The v2 injections (0.7-4 Earth radii, periods log-uniform) were also mostly below the noise: 11 of 100.
- v2 stored only the metrics of accepted or weak signals, so no rule could be judged by what it costs.
- v2 counted 0-1 false CANDIDATEs in about 100 null copies: too few to give a false-alarm rate.

## Measurement

1. TCE table (`tces`): every periodic peak above the search threshold, from real, injected, scrambled and inverted light
   curves, with every vetting metric.
2. Recovery: |dP| x T_span / P <= T14 and epoch within T14/2. Aliases P/2, 2P, 3P and P/3 are classed, not counted.
3. One outcome per injection: recovered, vetted_out:<flags>, below_threshold, alias:<class>, masked_out, no_detection.
4. Injections, after the LEO-Vetter tests (Kunimoto et al.): period uniform from 1 d to min(100 d, half the span), radius
   log-uniform 0.5-16 Earth radii, impact parameter uniform 0-1, redrawn until three transits are covered by data.
5. Null copies: the two orbits of each sector are swapped and the sectors are shuffled. Single-sector stars get one copy.
   Inverted copies stay as a second, independent null.
6. The truth campaign (60,000 injections, 100,000 scrambles) runs as its own worker at low priority and can be stopped and
   resumed at any copy. In-hunt copies (`[truth_meter]`) are off.

## VETTED tier

A VETTED signal passes every automatic test, like a planet candidate (PC) of LEO-Vetter. It is not a validated planet.

- Periodic, SNR >= 9, SDE >= 10, at least three transits, no flag; one entry per star and period.
- known: it matches a catalogued object that is not a known false positive or eclipsing binary.
- new: no match, and neither REJECTED by the review nor DEMOTED by the deep checks. The review status is listed.
- Always reported as known and new counts per SNR bin, with completeness C (recovered / injected, by expected SNR) and
  reliability R_FA = 1 - (escape rate in scrambles x stars searched) / VETTED signals, by detected SNR. Escapes are counted
  before the review, so R_FA is a lower bound. Bins without escapes also quote the 1-sigma limit (1.84 events).
- GOLD and SILVER (decision 0008) are unchanged. Only GOLD is offered for outside reporting.

Reports: `tools/vetted.py`, `tools/flag_cost.py`, `tools/audit_funnel.py`; output in `state/truth/`.

## LEO-Vetter in shadow (Phase 1)

leo-vetter 1.2.0 (GPL-3.0; used internally, not redistributed) computes its flux metrics and pass/fail tests for every new
TCE into `leo_metrics`. They accept and reject nothing. Its light curve input is the detrended 10-minute series that the
search used, and the star is the approximate main-sequence star of `analyze.stellar` with 10% errors. TCEs found before v3
have no LEO metrics, because their light curves were never stored.

## Gate

`tools/gate.py` keeps the v2 checks against the v2 baseline and adds five numbers: C by expected SNR; scrambled and inverted
escapes per 1,000 copies by SNR; known TOIs found and kept of 210; GOLD/SILVER membership with the criteria missed; runtime.
The first passed v3 gate becomes `state/gate/baseline_v3.json`.

## Faults of v2 fixed on the way

- "zero-size array to reduction operation minimum": when masks left no points to search, the single-event step took the
  minimum of an empty array. Such stars now end with the note `masked_out`.
- A download failure was stored as NODATA, so an archive outage removed stars from the hunt for good. Failures are now told
  apart from missing files, and those stars stay queued.
- Reviews and deep checks shared one process. On 2026-12-14 the deep checks ran for more than 12 hours and 350 CANDIDATEs
  waited without a review. They are now two workers.
- Run records ended as `aborted` or stayed open; a requested stop now closes the run as `ok`.

## Found by the first v3 gate (not changed here)

Gate 20261215T0420Z (a9f111d) reproduced every v2 number: review 146 of 168, injections 11 of 100, null escapes 0 + 1, known
TOIs 168 found and 125 kept of 210. The new numbers show two losses of strong planets. Of 115 injections with expected
SNR above 30, 62 were recovered.

1. `prep.detrend` drops points more than 30 sigma below the running median as glitches. In four injections checked by hand this removed
   61-86% of the in-transit points (depths 0.5-20%), which then fail "too few transits". Deep planets and planets of quiet
   stars are affected.
2. Strong signals with few transits miss the SDE limit (for example SNR 180, SDE 4). Decision 0004 found the same.

Both need their own decision, with a gate that shows the gain and the cost in false alarms.
