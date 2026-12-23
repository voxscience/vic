# 0007 A check that did not run never counts as passed; TRICERATOPS apertures for FFI-only stars

Date: 2026-12-14 (UTC). Status: accepted, pending gate.

## What happened

An outbox audit (tools/outbox_audit.py) on 2026-12-14 found 47 packages awaiting approval. 22 of them had no
TRICERATOPS result: tools/fpp.py had stopped with "no SPOC aperture pixels" (correctly refusing to compute a
false-positive probability without an aperture), deep.py caught the missing result file as an exception, stored
"failed: FileNotFoundError" and, because no rejection reason was added, marked the signal STRONG. publish.py then
packaged it. The cause of the aborts: since the queue was re-ranked by total coverage (2-min + FFI), many
candidates are on stars with TESS-SPOC FFI light curves only, which have no SPOC target pixel file.

## Containment (done 2026-12-14 ~21:30 UTC)

The 22 manifests were set to CHECKS_INCOMPLETE with the reason (tools/hold_incomplete.py); nothing deleted. The

## Fix

1. deep.final_status(): STRONG requires a numeric, finite FPP and NFPP. A missing, failed or timed-out
   TRICERATOPS run gives INCOMPLETE, which is never packaged and is retried once a day. Unit tests:
   tests/test_deep_status.py.
2. deep.py deletes any earlier triceratops_fpp.json before a run (no stale results) and records fpp.py's own last
   output line when no result is produced (the error was previously discarded).
3. tools/fpp.py: when fewer than three sectors have a SPOC target pixel file, the aperture is taken from the
   APERTURE extension of the light-curve files the search itself used (TESS-SPOC HLSP or SPOC LC; same bitmask
   and CRVAL1P/CRVAL2P pixel origin). The source of each aperture is recorded in triceratops_fpp.json.
   Verified on TIC 309616710 (FFI only): 9 aperture pixels in each of sectors 67-69.

## After merge

The 22 held signals are set to INCOMPLETE so the daily retry runs TRICERATOPS on them with the new apertures.
Those that pass are re-packaged as AWAITING_APPROVAL; the rest are demoted with the reason.

## Also noted (not changed here)

Difference imaging produced a result for 8 of 47 packages. It is evidence, not a required check (TRICERATOPS
models every Gaia neighbour), but its absence is shown in each package. Making it work for FFI-only stars is a
follow-up.
