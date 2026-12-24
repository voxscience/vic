# 0088: flag accuracy on planets injected into confirmed-planet host light curves (real planets masked)

Date: 2026-12-24 (UTC 05:04, before any run). Status: proposed.
Why: 0086 injections on quiet hosts passed even the known-bad v1 flags (L35), so they cannot certify a flag.

## Method
Hosts: the stars of the development-part CP/KP of population_0083 (holdout untouched). Every catalogued TOI on the host is
masked at its real times (1.5 durations) before injecting. 5 planets per host (truth.inject streams hostflaginj1..5; batman,
quadratic limb darkening). vet() and the LEO tests at the injected ephemeris, 0081 statistics off and on, as in 0086.
Tool tools/flag_inject_hosts.py (sha256 5957d73e04ae5f8765f26519a567d5b5fa484d39cdaa6b649f1e02deb320f2e6). Measured population: injections with SNR_red > 10.5. Runs on the second machine
(cross-checked 2026-12-24).

## Validity condition (fixed now; checked first)
The method is valid only if it reproduces the known failures: each of the v1 odd/even, v1 secondary and v1 variable-star flags
must flag more than 2% of the measured injections (point estimate). If any of them does not, the method is declared
insensitive, as 0086, and no flag is certified by it.

## Pass marks (only if valid)
Per light-curve flag, release-candidate rule (as 0086's table): one-sided 95% upper bound <= 2% -> PASS for A4 (with the
confirmed-planet rate not FAIL); lower bound > 2% -> FAIL.

## Result (06:07 UTC 2026-12-24; second machine, commit ba045f5)
4,485 injections into 399+ development CP/KP hosts (real TOIs masked); 4,260 ran, 856 measured (SNR_red > 10.5, 399 hosts).
Validity condition: v1 odd/even 0.93%, v1 secondary 2.34%, v1 variable-star 1.05% -> two of three below 2% ->
**method declared insensitive by its pre-registered rule; no flag certified by it.**
| Flag (share of 856 measured injections, 95% interval) | v1 | red-noise (0081) |
|---|---|---|
| too-few-transits | 4.32% (3.24-5.65) | same |
| secondary | 2.34% (1.55-3.38) | 0.12% (0.01-0.55) |
| variable-star (v1) | 1.05% | same |
| odd/even | 0.93% (0.47-1.68) | 0.23% |
| not-in-both-halves 1.05%, one-transit-dominates 0.82%, systematic-period 0.47%, centroid 0.12% | | |
LEO: FA:invalid_transits 4.8%, FP:secondary 3.6%, FA:single_event 1.5%.
Reading (not a grade): the validity control was set from the catalogue-ephemeris rates (5-8%), which L38 showed were inflated.
At the pipeline ephemeris the same v1 flags fire on 1.57%, 2.26% and 1.48% of real confirmed planets - close to these injection
rates (0.93%, 2.34%, 1.05%). So the injections may well be faithful and the control premise was wrong. The pre-registered rule
stands: nothing is certified from 0088. too-few-transits at 4.3% on injections (lower bound above 2%) is a diagnostic lead
(injections with 2-3 transits in the data), to be checked against the population rate (1.13%) before any change.
