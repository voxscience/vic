# 0104: ten signal places per star, and a repeat of an earlier period uses none (D1)

Date: 2026-12-24 (UTC 20:22). Status: PROPOSED.

## Evidence
D1 development run (pre-v5 switch set, L51; 1,000 pre-registered hosts): of 1,641 copies at expected SNR >= 12 with >= 5
transits, 225 were never found; 107 of those had all 5 signal places used first, mostly by eclipsing-binary eclipses and
secondaries, stellar variability and repeats of the same period (64 of 107 had a repeated period among the 5). Hosts were
brighter (median Tmag 9.9 against 11.3).
Research (research_notes/Vic D1 completeness remediation/iterative_search.md): Kepler DR25 TPS allows 10 TCEs per star, chosen
because the most KOIs on one star was 7, reached on 139 of 17,230 stars (Twicken et al. 2016); a detection failing the
robust-statistic or chi-square vetoes never becomes a TCE and the search continues; TESS SPOC allows 6 (Guerrero et al. 2021);
QLP searches until no significant peak remains (Huang et al. 2020). All three remove 3 transit durations per transit, as Vic.
Christiansen et al. (2015): 46 of 78 unexplained missed injections at expected MES > 15 were on strongly variable or EB hosts.

## Rule
1. Up to 10 periodic signals per star (was 5), the Kepler DR25 number.
2. A signal flagged repeat-of-earlier-signal (P/2, P or 2P of an earlier one) does not use a place; at most 20 searches per star.
No parameter was chosen from Vic's own results; both come from the Kepler pipeline. Not evaluated on the graded D1 hosts.

## Pass marks (fixed now)
1. D1 on the release candidate (graded run, sample_d1): reported with and without the switch on the copies where the search
   without it used all places; the switch must not lower D1.
2. Population run (v5 population): TFOP FPs reaching CANDIDATE, no significant rise (one-sided McNemar p >= 0.05); CP/KP not
   significantly fewer.
3. Trial gate: scrambled and inverted copies within the 0069 bound (more searches per star are more chances for a false alarm).
Development check (not a grade): 300 hosts disjoint from every pre-registered sample (ops/calibration/sample_d1dev.development.json).

## Amendment 1 (2026-12-24 ~22:40 UTC, before any 0104 population result)
Mark 2 is graded on the subset where the switch can change anything: the 470 population keys whose v5 search used all 5 places
(ops/calibration/subset_0104.keys, sha256 8978342670411ff4..; the v5 run has no key with more than 5 signals). Every other key's
search is identical with and without the switch (the loop ends before the place limit). Paired with ~/rule-root-popv5 on those keys,
switch search_slots_0104 alone. Development check dropped; mark 1 comes from the graded D1 run, mark 3 from the
v5.2 gate.

## Result (01:09 UTC): marks pass, but NOT IN v5.2 (deferred)
470-key subset (467 paired; tools/pop_grade.py against ~/rule-root-popv5; ~/m3/grade_0104.json):
- TFOP FPs reaching CANDIDATE: 56 -> 54 (0 gained, 2 lost) -> no rise, PASS.
- CP/KP: 224 -> 223 (0 gained, 1 lost; p_fall 0.5) -> no significant fall, PASS.
- New defect: TOI-1469.01 (HD 219134 b, red SNR 36.5) is demoted. The extra places let the search pick up a noise signal at 2P
  (6.184 d, red SNR 4.8, phase 0.21). It counts as a second-dip train, and albedo 11 means no occultation explains it, so it is
  taken as binary evidence. Under v5 (5 places) the search never reached it. A3 (strong planets lost with no cause) would go from
  0 to 1 -> A3 FAIL.
- Tried offline: an evidence floor (a repeat counts only if the later signal has red SNR > 8). On the development half it lets 11
  more TFOP FPs reach CANDIDATE (p = 0.0005) and rescues no CP/KP, so weak repeats are real binary evidence. Not proposed.
D1 and A5 on v5.2 were restarted
  without it at ~01:15 UTC. The 0104 run on D1 copies was stopped part-way; its rows are kept on the second machine in
  ~/d1rc_0104. 0104 returns in the next iteration together with a fix for look-elsewhere repeat evidence, for example a
  trial-corrected significance for the later signal.
