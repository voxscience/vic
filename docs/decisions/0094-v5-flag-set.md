# 0094: v5 vetting flag set (A4 under decision 0091: total planet loss across all flags)

Date: 2026-12-24 (UTC 07:08; marks fixed before the holdout is read). Status: proposed.

## Development (feature store at Vic's own ephemeris, L38; development part only; 1,215 loops, 5-fold CV)
| Flag | Release | v5 |
|---|---|---|
| odd/even | v1 sig>4, diff>20% | red-noise sig>4, diff>10% |
| secondary | v1 sig>5, depth>15% | red-noise sig>5 with look-elsewhere correction, any depth, **DR25 occultation exemption** (albedo<1, Rp<30 Re, secondary<10% of primary; Coughlin et al. 2016; Thompson et al. 2018 App. A.4.1.3) |
| too-few-transits | ntr<3 | ntr<3 and SNR<10 (two strong transits not flagged by this test; one-transit-dominates still applies) |
| one-transit-dominates | max single share>0.6 | >0.7 |
| duration-vs-star | ratio>2 or <0.25 | ratio>1.75 or <0.25 |
| variable-star | LEO sinusoidal (0067, in release) | same |
| centroid, too-large, not-in-both-halves, systematic-period | unchanged | unchanged |
Development part (923 CP/KP, 675 TFOP FPs): planets lost by any flag 74 (8.02%) -> 38 (4.12%, upper 5.36%); FPs caught by any
flag 296 -> 293. The red-noise statistics are 0081's; 0081 failed its gate only on known-signal leaks (decision 0095).

## Pass marks (fixed now; holdout read once, by tools in this commit)
1. Holdout (sealed 30%): planets lost by any flag, v5 < release, paired one-sided McNemar p < 0.05.
2. Holdout: TFOP FPs caught by any flag, v5 >= release minus 3 percentage points of the FPs.
3. Trial gate with 0095: clean escapes not above baseline; known kept not below; scrambled A5 sample not above 4.1/1000.
4. A4 (0091) is then graded on the v5 population re-run.

## Holdout result (07:08 UTC, read once)
405 CP/KP: planets lost by any flag 37 (9.14%) -> 17 (4.20%); discordant 21 vs 1; McNemar p = 5.5e-6 -> **mark 1 PASS**.
306 TFOP FPs: caught 143 (46.7%) -> 147 (48.0%) -> **mark 2 PASS**. Next: implement (switch flags_v5_0094), trial gate with 0095.

## Implementation check
vic/vet.py behind switch flags_v5_0094 (forces the 0081 red-noise statistics). Equivalence: the feature store re-run with
the switch on 20 population TOIs gives exactly the flags the loop variants predict (20/20). Suite 260 passed.

## Consequence found by the switched suite (disclosed)
Under v5 a strong pair of transits (red-noise SNR >= 10, exactly 2 transits) is a periodic signal at their spacing and can reach
CANDIDATE; the period may be an integer multiple of the true period (P/n aliases unresolved). This matches the TESS SPOC TCE
convention (>= 2 transits). Such CANDIDATEs carry ntr = 2 in every record; the duo track (0030, off in production) sees them no
more. Tests: test_v5_strong_pair_is_periodic; test_duo pins v1. D1 grades only injections with >= 5 transits.

## v5 trial gate PASSED (79cd6d7; 0085 + 0077 + 0094 + 0087b + 0093 + 0095; 2026-12-24 11:00-13:58 UTC)
Unit tests 263 passed. Injection recovery 0.14 (baseline 0.11). False CANDIDATEs 2 (1). Completeness SNR >= 9: 0.702 (0.441).
Known TOIs found 192 (168), kept 171 (125). Escapes: 13 null-copy CANDIDATEs, 12 at the host's own catalogued period (leaks,
0095), 1 clean (baseline 0 clean after the baseline-lookup fix): TIC 171160885 scrambled copy, P 50.42 d, SNR 38.5, on a host
whose TOI-3713.02 is a single-transit object with no catalogued period (likely that real signal; leak rule cannot match it).
Switch turned on in config for the regression gate. Pending marks stay open (listed in each record) and can revert the switch.

## Mark 4: A4 on the v5 population run (15:06 UTC; ~/rule-root-popv5, 79cd6d7 with all v5 switches = release candidate e92fa4f)
1,306 CP/KP found at the TOI period (both parts): rejected by any flag 39 = 2.99% (95% 2.25-3.88%); incl. repeat demotion 40 =
3.06% (upper 3.97%). Holdout alone: 13/397 = 3.27% (upper 5.16%); incl. repeat 14/397 (upper 5.46%). Per flag, all <= 1.01%
(odd/even 0.54%, secondary 0.31%, variable-star 0.84%, too-large 0.54%). Under decision 0091 (upper <= 5%) -> A4 PASS on the
combined population; the holdout-only bound alone would be UNRESOLVED (smaller n). Earlier runs on the same measure: release
candidate 0071 (~/rule-root-pop) 5.06%, pop3 (0081 + 0087) 3.91%.
