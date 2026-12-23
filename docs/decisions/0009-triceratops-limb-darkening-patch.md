# 0009 Local patch to TRICERATOPS 1.1.0: nearest-grid-point limb darkening

Date: 2026-12-14 (UTC).

## Problem

Re-running TRICERATOPS on held packages (decision 0007) failed for some stars with "ValueError: can only convert an
array of size 1 to a Python scalar" (TIC 105262398, 141642933). Traceback: marginal_likelihoods.lnZ_SEB, line 1227.
For the eclipsing-binary-on-target scenarios (lnZ_PEB, lnZ_SEB) TRICERATOPS looks up the companion's quadratic
limb-darkening coefficients by exact match on Teff (rounded to 250 K) and logg (rounded to 0.5 dex) in the table
for the nearest metallicity. When that grid point is absent the calculation stops. 1.1.0 is the latest release on
PyPI (checked 2026-12-14), so no upstream fix is available. Without a fix these stars can never complete A1 and
can never reach GOLD under decision 0008.

## Decision

patches/triceratops_ld_nearest.py patches the installed marginal_likelihoods.py: an exact match behaves exactly as
before; otherwise the table row nearest in (Teff/250 K, logg/0.5 dex) is used and counted in LD_FALLBACKS.
The original file is kept as marginal_likelihoods.py.orig_1.1.0. Patched file sha256:
1bcf30b2225d5e2cdadd2ad919f1a1879670afe89a84e250ae69d2ed575a6118.

Every triceratops_fpp.json now records local_patch: applied, name, ld_fallbacks (how many draws used the
fallback in that run) and the sha256 of the module that ran. Packages built from a run with ld_fallbacks > 0 must
say so in their summary (to do: publish.py).

## Why this is acceptable

Limb darkening only shapes ingress and egress of the simulated eclipses; it does not add or remove scenarios, and
the nearest grid point differs by at most one step (250 K or 0.5 dex). Results computed before the patch used exact
matches only and are unaffected (the patched code path is identical for them).

## Also seen

One re-check (TIC 160489326) failed with a numpy memory error while several TRICERATOPS runs overlapped with the hunt
and two false-alarm workers; RAM was 17.6 of 31.9 GB free shortly afterwards. It failed safely (INCOMPLETE, retried
automatically). If it recurs, TRICERATOPS runs will be limited to one at a time.
