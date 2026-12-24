# 0065: a signal found again after masking demotes the earlier one only if it is a second dip train (trust test A2)

Date: 2026-12-23. Status: **withdrawn 2026-12-23** before any trial gate.

## Problem (measured)
Trust test A2 requires 0 known planets lost to self-demotion. The A1 loss report on gate 45ba016 finds 3: TOI-5043.01
(SNR 130), TOI-1870.01 (SNR 289), TOI-2214.01 (SNR 101). Each was CANDIDATE until a later signal at the same period
(within 0.1%) appeared after masking, and the search then demoted the planet. Root cause: the mask follows a linear
ephemeris that is slightly off; over multi-year baselines the transits drift out of it and the residual is found again.
That says the mask was incomplete, not that the planet is false.

## Method
`analyze.repeat_kind`: if the repeat's epoch lies on the earlier signal's transits (phase within 1.5 transit durations,
period ratio 1 or 2), it is a residual: the earlier signal keeps its verdict and the repeat is flagged
`residual-of-earlier-signal`. If it lies at another phase (a second dip train at the same period: secondary eclipse) or at
half the period, the earlier signal is demoted as before, now with the reason and phase recorded. The binary-evidence
purpose of the old rule is kept; only its false trigger is removed. Unit tests: tests/test_repeat_kind.py.

## Development set (not evidence)
The 3 losses above (gate 45ba016) were used to diagnose the problem; they are not evidence for adoption.

## Trial plan (pass marks fixed before the trial gate)
Trial gate with VIC_TRIAL_SWITCHES=repeat_phase_check (alone, so its effect is attributable) against gate 45ba016:
(a) known planets kept >= 149 of 210, 0 lost to self-demotion (A2), every new loss listed with its cause;
(b) injection completeness not lower than baseline beyond its binomial 95% interval;
(c) scrambled / inverted false candidates not above the A5 baseline at 95%;
(d) binary leakage on the 0064 EB sample (sample_eb_leak_0064): CANDIDATE rate with the switch not above without it
    (paired, McNemar exact one-sided 5%).

## Outcome (development check, 2026-12-23): withdrawn
With the switch on, the 3 demotions stayed: the repeats lie at phase -0.45, -0.47 and -0.40 of the planet signal, not on its
transits. On TOI-1870.01 the repeat is a broad 11-h dip near phase 0.5, and a direct box fit at phase 0.5 of the 1.1%-deep
transit gives 208 +- 40 ppm (5 sigma): binary-like evidence (ellipsoidal variation or a secondary). All three are TFOPWG PC
(unconfirmed) with deep transits (0.35-2.6%). The old rule was doing its job; the diagnosis "ephemeris drift" was wrong.
Kept: the demotion reason now states the phase and whether it is a mask residual or a second dip train (record only).
Lesson: A1-A3 must be measured on confirmed planets; the regression benchmark is 73% PC (decision 0066 and follow-up).
