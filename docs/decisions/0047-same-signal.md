# 0047: An identical re-detection reuses its signal row

Date: 2026-12-21. Status: proposed.
Needs the regression gate (hunt code).

## Why
The feeder re-searches finished stars (more sectors, newer rules). When neither the light curves nor the code changed, the
search reproduces the same signals bit for bit, and each copy is written as a new signal, reviewed and deep-checked again.
Since 2026-12-14: 2,997 reviews, 375 of them re-detections, 145 of those deep-checked again (~15-20 h of deep time in a week,
the slowest stage). Each repeat is also another TRICERATOPS Monte Carlo draw (see 0046).

## Rule
Before writing a signal, the hunt looks for a stored signal of the same star with the same kind, verdict, known label, flags,
period, epoch, duration, depth and SNR (exact float equality). If there is one, its id is reused (the TCE row links to it) and no
new row is written; the run counts `signals_unchanged`. Any difference at all (new data, new code, new catalogue label) writes a
new row as before. New index signals(tic) for the lookup.

## Check on real data
The 119 signal rows of a re-search of 76 scored stars on 2026-12-21: 77 matched their stored originals exactly; 42 did not
(the current code finds slightly different periods or durations for those stars than the code that first searched them) and
are correctly kept as new results. Unit tests: tests/test_same_signal.py.
