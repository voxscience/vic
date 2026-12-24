# 0066: flag-accuracy benchmark on TFOP-confirmed planets and TFOP false positives (trust test A4)

Date: 2026-12-23. Status: accepted.
started (05:07 UTC), before any result was read; the sample and its hash were committed first (e02946e).

## Why
Trust test A4 requires each vetting flag to be measured on known planets and known false positives. The regression benchmark's
210 "known planets" are 153 TFOPWG PC (unconfirmed), 28 CP, 28 KP and 1 APC, so a flag that fires on one of them may be right.
0065 showed this concretely: three "self-demoted planets" carry binary-like evidence. A4 needs planets whose nature is settled.

## Sample (pre-registered)
ops/calibration/select_flagbench.py -> sample_flagbench_0066.preregistered.json, sha256
348726c17cfcb0b220fbcc6ef76a113e996f3dcb9deb42c45efb7006422bd1bc. ExoFOP TOI list (state/toi.csv): TFOPWG CP or KP (planet) and
FP (false_positive), period 0.5-30 d, one TOI per star, excluding the regression benchmark and the 0058, 0062, 0063 and 0064
samples; 300 of each (eligible 1,090 and 1,216), seed 20261227. Never used for tuning: a threshold re-derived from these data
must be checked on an independent draw before adoption.

## Method
tools/flag_bench.py: vet() runs at the TOI catalogue ephemeris (period, epoch, duration) on the prepared light curve, exactly as the
search calls it, with no known objects (blind). Search luck does not enter. Stars without 2-minute data are recorded as errors.

## Pass mark (from 0060)
A flag fails A4 if it fires on more than 2% of confirmed planets. Each rate is given with a Wilson 95% interval, and the catch rate
on false positives is reported alongside it, because a flag that rejects few planets but catches nothing is also not useful.

## Limits
TFOP FP includes nearby-star contamination, which a light-curve flag cannot see. CP/KP hosts are brighter on average than the
stars Vic searches. Both are stated with the result.
