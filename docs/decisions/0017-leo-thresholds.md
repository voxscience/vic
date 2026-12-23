# 0017 Tuned LEO-Vetter tests

Date: 2026-12-15 (UTC). Status: proposed.

## Method

Differential evolution over the LEO false-alarm limits, minimising sqrt((1 - C)^2 + (1 - R_FA)^2) on half of the stars. The other half
and the 210-TOI benchmark test the result.

## State

There are too few scrambled signals with LEO metrics: 20 in one half and 0 in the other, against 64 and 11 injections. A fit to that
would describe the noise. About 300 scrambled signals per half are needed, roughly 6,500 scrambled copies. The truth campaign of the
live system collects them.

## Recommendation

No decision yet. Run the tool again when the campaign has about 6,500 scrambled copies, and report the Poisson interval with it.
