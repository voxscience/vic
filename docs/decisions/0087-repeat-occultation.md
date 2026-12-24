# 0087: repeat-of-earlier-signal demotes only what a planet cannot explain (mask residuals never; occultation albedo test)

Date: 2026-12-24 (UTC 01:09; pass marks fixed before the run). Status: proposed.

## Evidence (decision 0083 population search, release candidate 27c86dc)
Of 1,040 strong (SNR_red >= 12) confirmed planets found at the right period, 31 end WEAK only because a later signal repeated
them after masking: 4 pure mask residuals (A2 failures) and 27 "second dip trains", mostly deep hot Jupiters (TOI-157.01,
102.01, 1151.01, ...). Lesson L34. The current rule (since v1, kept by the withdrawal of 0065) demotes in every case.

## Field practice
Kepler Robovetter does not reject a TCE because a later TCE of the same system sits at its phase 0.5: it tests whether that
signal is the secondary of the earlier one and keeps the earlier as a planet candidate when the secondary is consistent with a
planetary occultation, i.e. implied geometric albedo < 1 (Coughlin et al. 2016 §A.3.3; Thompson et al. 2018 "planet
occultation" minor flag). A residual of an incomplete mask is a property of the search, not of the star.

## Rule (switch repeat_0087)
A later signal at period ratio 1/2, 1 or 2 of an earlier one still gets the flag repeat-of-earlier-signal itself, and the
earlier signal records repeat_info (kind, phase, implied albedo). The earlier CANDIDATE is demoted only when the repeat is a
second dip train with implied albedo Ag = depth2 (a/R*)^2 / depth1 > 1 (a/R* from the catalogue density, circular orbit).
Mask residuals never demote. When Ag cannot be computed, the old behaviour stays (a check that did not run did not pass).

## Pass marks (fixed now)
Population re-run with the switch on, CP/KP and TFOP FP of population_0083 (both parts; this is a rule correction, not a
threshold fit: Ag > 1 is a physical bound, nothing is tuned):
1. Confirmed planets demoted by a repeat: 31 -> at most 3 (95% upper bound on the remaining rate <= 0.5% of 1,040).
2. TFOP false positives reaching CANDIDATE: no significant rise (paired one-sided McNemar p >= 0.05 for "more FPs").
3. A2: 0 confirmed planets lost to a mask residual.
4. Trial gate and the combined regression gate.

## Partial result (03:47 UTC): CP/KP arm (1,389 measured; TFOP FP arm running, ~/rule-root-pop3)
Strong (SNR_red >= 12) CP/KP found at the TOI period: 1,182. Demoted by a repeat: 33 with the old rule (reconstructed from
repeat_info on the same run) -> 5 with 0087. CP/KP reaching CANDIDATE 1,126 -> 1,154 (+28, none lost).
- Mark 1 (at most 3 remain): **FAIL as pre-registered** (5). The 5: TOI-1408.01 and .02 (albedo 2.0; a two-planet system, the
  "second dip" is likely the other planet), TOI-1912.01 (1.9), TOI-5144.01 (1.18), TOI-4495.01 (8.0). Not loosened.
- Mark 3 (A2, no mask-residual losses): **PASS** (0).
- Mark 2 (TFOP FPs): pending the FP arm.
Next iteration (judged on fresh data): a repeat whose period and phase match another known signal of the same star is a second
planet, not a secondary; eccentric occultations need the phase-free albedo test.

## Status (05:52 UTC 2026-12-24): NOT ADOPTED - mark 1 failed as pre-registered
Mark 1 allowed at most 3 demoted confirmed planets; 5 remain. The queued trial gate was cancelled (a gate cannot rescue a failed
pre-registered mark). The release ships with the old repeat rule; A2 stays FAIL on the population (4 mask-residual losses).
Next iteration 0087b: (a) a repeat at a period/phase matching another signal found on the same star is a second planet, never a
secondary; (b) phase-free albedo for eccentric orbits. 0087's own population has now been seen, so 0087b is judged on data not
used to design it: confirmed planets that are not TOIs (NASA Exoplanet Archive planets with TESS 2-minute data, e.g. ground-survey
hot Jupiters), drawn and hashed before the run.
Check of that plan (2026-12-24): the archive lists 4,830 transiting confirmed planets with a TIC; 3,144 are on stars with no TOI,
but only 52 (49 stars, mostly K2) have 2-minute data, Tmag < 13, P 0.5-30 d and depth >= 1,000 ppm - almost every TESS-detectable
known planet is already a TOI. 52 cannot support a 0.5% bound; 0087b will be reported as development evidence on the population
(disclosed as seen), with the 52 non-TOI planets and the gate benchmark as the independent checks.

## Mark 2 (TFOP FP arm, 06:17 UTC): FAIL
981 TFOP FPs found at the TOI period. Reaching CANDIDATE: 374 with the old rule (reconstructed from repeat_info on the same run)
-> 384 with 0087; 10 discordant, all in the direction of more FPs; one-sided McNemar p = 0.001 -> **FAIL** (mark: p >= 0.05).
9 of the 10 are "mask residual" repeats that 0087 exempts (e.g. TOI-568.01, 946.01, 464.01): eclipsing binaries leave residuals
after masking just as planets do, so ignoring residuals lets binaries through. 0087 fails marks 1 and 2.
Code note: the record says "when Ag cannot be computed, the old behaviour stays", but the code exempts a second dip with no Ag
(analyze.py repeat block). No FP record had a missing Ag, so the results above are unaffected; 0087b must match its record.
Lesson for 0087b: do not exempt residuals; fix their cause - re-mask with the fitted duration (wider mask) and search again, so a
repeat that survives a correct mask is real evidence. The P/2 two-dips-per-orbit exemption stays a candidate rule.
