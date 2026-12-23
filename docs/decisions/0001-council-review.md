# 0001 Adopt the council report

Date: 2026-12-14.

Document: "Vic improvement review: scientific council report",
https://claude.ai/artifact/9WWAsrL9qCH3yd3p8hGA4v (cited sources listed in its References section).

Decision: implement ten improvements in four gated phases, measurement first:

1. Measure: truth meter (injection-recovery), measured thresholds (inverted and scrambled light curves),
   instrument-glitch veto; candidate B's false-alarm probability.
2. Sensitivity: unbinned data, transit-shaped template, detrending ensemble, Gaia DR4 stellar radii.
3. Reach: two- and single-transit search, faint stars via TESS-Gaia light curves.
4. Second opinion: ExoMiner++ score (advisory only).

Conditions on every change: behind a switch in config/vic.toml; accepted only if tools/gate.py shows
no loss of injected planets and no rise in false alarms (2 sigma) against the baseline; one change live at a
time; recorded in this log with the gate report and commit.

Candidate B (TIC 160585062, P = 17.39 d) is not to be called validated until its false-alarm probability is
measured, its pixel-level test is conclusive, and the multi-planet boost is applied.
