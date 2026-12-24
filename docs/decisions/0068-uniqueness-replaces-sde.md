# 0068: replace the SDE requirement of the CANDIDATE rule with the model-shift uniqueness test (risk I2)

Date: 2026-12-23. Status: proposed, behind switch `uniqueness_gate`.

## Problem (measured)
The CANDIDATE rule (0013) needs red-noise SNR > 10.5 **and SDE >= 8** (or red-noise SNR > 30). SDE is the BLS peak height in
units of the spectrum's scatter; it falls as baselines grow and when residual variability roughens the spectrum (risk I2, open
since v3). Confirmed planets lost to it: TOI-2128.01 (red-noise SNR 14.1, SDE 5.3) in gate 45ba016; TOI-1066.01 in the 0064
trial (box SNR 61, red-noise SNR 22, SDE 2.9). SDE has no published threshold for multi-sector TESS data; 8 was set in v1.

## Method (published)
Kepler and TESS vetting judge whether a detection is unique with the model-shift tests (Rowe et al. 2015; Coughlin et al. 2016;
Thompson et al. 2018; LEO-Vetter, Kunimoto et al. 2025): MS1 = sig_pri/F_red - FA1, MS2 = sig_pri - sig_ter - FA2,
MS3 = sig_pri - sig_pos - FA2, with FA1, FA2 the Gaussian false-alarm thresholds for the number of independent phases and F_red the
red-noise ratio. A signal is unique if none of MS1-MS3 falls below the LEO-Vetter defaults (0.2, 0.8, 0.8). With the switch on,
the rule becomes: duration/period <= 0.15 and ((red-noise SNR > 10.5 and unique) or red-noise SNR > 30). LEO metrics are computed
on the light curve the signal was found in, only for signals that reach the SNR part. Thresholds are the published defaults, not tuned.

## Trial plan (pass marks fixed now)
Run with the switch alone and together with 0064 and 0067 (the losses are a chain: search -> flags -> SDE; 0064 trial showed found
planets stopped by flags and SDE). For each configuration against gate 45ba016:
(a) confirmed (CP/KP) benchmark planets kept: higher than baseline, every new loss listed with cause;
(b) scrambled false CANDIDATEs not above A5 (4.1 per 1,000, 95%), inverted 0 of 100;
(c) injection completeness at expected SNR >= 9 not lower beyond its 95% interval;
(d) flow calibration F4/F5 not worse; 0062 EB sample CANDIDATE rate not higher (paired McNemar, one-sided 5%).

## Trial gate result (2026-12-23 06:07 UTC, commit 1319c1a): FAILED, not adopted as designed
| Check | Baseline 45ba016 | uniqueness_gate |
|---|---|---|
| Scrambled false CANDIDATEs | 4.10 per 1,000 | **20.49 per 1,000** (pass mark (b): fail) |
| Inverted | 0 of 100 | 0 of 100 |
| Confirmed (CP/KP) planets kept | 44 of 56 | 45 of 56 (TOI-2128.01 rescued) |
| All known objects kept | 149 | 153 (kept TOI-6976.01, 3452.01, 4900.01, 2128.01, 2962.01; lost TOI-1434.01, not unique) |
| Injections as CANDIDATE | 11 of 100 | 11 of 100 |
Reading: SDE was doing noise rejection that MS1-MS3 alone does not. LEO-Vetter and the Kepler Robovetter never use the
model-shift tests alone: they are one part of a false-alarm suite (chases, SHP, single-event dominance, DMM, data gaps, ...).
Next design (not trialled yet): replace SDE with the full LEO false-alarm suite at its published defaults, not with MS1-MS3 alone.
