# 0052: TRICERATOPS with a missing TESScut cutout

Date: 2026-12-22. Status: proposed.

## Problem
TRICERATOPS skips a sector whose TESScut cutout fails (it prints "Sector N raised exception. Ignoring for validation."), but
tools/fpp.py still passed that sector's aperture, so calc_depths read a pixel map that did not exist: IndexError, and the lead stayed
INCOMPLETE (4 leads on 2026-12-21: TIC 328757733, 322307413, 349522732, 375056681).

## Rule
fpp.py reads which sectors TRICERATOPS skipped. It retries twice (TESScut is flaky), then drops those sectors together with their
apertures, which is what TRICERATOPS already intended, and records them in sectors_for_apertures as dropped. No sectors left = ABORT.

## Check
TIC 322307413 (copy of package 335904): sector 29 cutout failed three times; sector 29 dropped; result FPP 0.056, NFPP 0.028 from
sectors 69 and 68. Before: IndexError, no result.

## Known cost
Each retry rebuilds the TRICERATOPS target, which repeats a slow MAST catalogue query (~8 min here). Architecture step P2 (prefetch
cutouts as their own retryable task) removes that.
