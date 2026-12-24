# 0063: flow calibration (signals of known truth followed through search and review), pre-registered

Date: 2026-12-23. Status: adopted.
(sha256 a4736ea78937e9a3c2d6491545f6dfd32a903e721032b3287a026ad32c90419a, logged 2026-12-22 22:36 Eastern before any run).

**When this was written.** After a 2-host smoke run had produced 10 of its 14 records, all at the search stage (no copy had reached
review; 0 of 4 injected planets recovered, all 4 below an estimated SNR of 3; 4 of 4 simulated binaries recovered and stopped at
search). Those 2 hosts are the first 2 of the frozen sample and stay in it; every result is reported with and without them.
The pass marks below do not depend on anything the smoke run showed.

## Why
The regression gate measures the search stage on injections and the review stage on known TOIs. Nothing measured how each vetting
check behaves on signals whose truth is known exactly, on the same light curve, through both stages. The Kepler DR25 catalogue did
this with injected transits (completeness: Christiansen 2017, Coughlin 2017) and with inverted and scrambled light curves
(false-alarm reliability: Thompson et al. 2018); LEO-Vetter (Kunimoto et al. 2025) reports per-check pass rates on injections and
simulated false positives in the same way. This is that measurement for Vic.

## Design
150 quiet hosts (searched, no CANDIDATE, no TOI, not in the known-planet or TESS EB lists, not in the benchmark or the 0058/0062
samples, Tmag 9-12.5, >= 2 sectors), drawn with seed 20261225 from 549,113 eligible stars. Seven copies per host: 2 injected planets
(truth.inject: radius log-uniform, period log-uniform, b uniform 0-0.9), 3 simulated eclipsing binaries (simfp: visible secondary,
odd/even depth difference, grazing V-shape), 1 inverted and 1 scrambled copy. Every copy is searched with the release code; every
copy the search makes a CANDIDATE is reviewed on that same copy. Truth is known by construction, so blinding does not apply; the
protection against tuning is that the pass marks are fixed here and no threshold changes on this sample (any change found
necessary goes through its own decision record and is tested on a different sample).

## Pass marks
The A-tests of the trust standard (0060) are defined on known benchmark planets. These are their counterparts on injected
signals: supporting evidence, reported next to the A-tests, never a substitute for them.

| Test | Question | Pass mark | Origin of the mark |
|---|---|---|---|
| F1 Completeness | What share of injected planets survives search, and then review? | measured only: by radius and period bin, with Wilson 95% intervals | no external standard; it is a measurement (DR25 reports it the same way) |
| F2 Strong planets kept | Do injected planets found at their period with search SNR >= 12 end below CANDIDATE or get rejected at review? | 0, except through a check that itself passes F3; every loss listed with its rule | mirrors 0060 A3 |
| F3 Check false-flag rate | How often does each check fire on injected planets found at their period? | <= 2% per check (point estimate; 95% upper bound shown); checks seen on fewer than 50 planets reported as "too few" | mirrors 0060 A4 |
| F3b Self-demotion | Are injected planets lost as "repeat-of-earlier-signal"? | 0 | mirrors 0060 A2 |
| F4 Binaries stopped | Do simulated binaries reach SHORTLIST? Which check stops each type? | 0 at SHORTLIST; catch rate per check per type measured | mirrors 0062 EB (0 top tier). K1/K2 cannot fire: hosts are in no catalogue, so this tests the non-catalogue checks alone |
| F5 Noise | Do inverted or scrambled copies become CANDIDATE or SHORTLIST? | 0 at SHORTLIST; scrambled CANDIDATE count < 3 of 150 (with the 2e15cd4 baseline of 4.1 per 1,000, 3 or more has probability < 5%); inverted: fails if the 95% lower bound of its rate exceeds 3% (the 95% upper bound of the 0/100 baseline) | mirrors 0060 A5 |

## Known limits, stated before the results
- The binaries are simulated (simfp), not real; the real-EB test is 0062 EB.
- A binary drawn near the 13.7-day TESS orbital period is stopped by the systematic-period check, which would stop a planet there
  too. Catch rates are reported with and without that check.
- Review runs without pixel data: difference images and TRICERATOPS are not covered (calibrated on real objects in 0058/0062).
- With 150 hosts, a 2% rate is about 3 planets: intervals are wide, and the report says so.

## Order
Smoke run (2 hosts) -> full 150 in the background -> `tools/flowcal.py report` -> results logged, recorded in
docs/REVIEW_TRACEABILITY.md (R1.7, R1.11, R2.D2) and next to A2-A5 in state/trust_status.json as supporting evidence.
