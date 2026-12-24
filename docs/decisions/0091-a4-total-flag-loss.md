# 0091: A4 judged on total planet loss across all flags (amends 0060 A4)

Date: 2026-12-24 (UTC 06:15).
revisit"); recorded with AI assistance (Claude). Status: ADOPTED, **to be revisited** (see below).

## New pass mark
A4 is judged on the share of confirmed planets (CP/KP) rejected by **any** planet-rejecting vetting flag, measured on the
signals Vic itself finds at the right period (L38): one-sided 95% upper bound <= 5% -> PASS; lower bound > 5% -> FAIL; target
point value 2%. Every flag's own rate and bound is still reported; a flag whose upper bound exceeds 2% triggers a review of that
flag (not a gate FAIL on its own).

## Source
No published per-flag limit exists. The published quantity is total loss: the Kepler DR25 Robovetter rejects 44 of 2,279
confirmed planets = 1.93% across all metrics (Thompson et al. 2018 §7.2) - the target. The 5% bound is derived: it gives room
for the sample-size uncertainty at n ~ 1,000 (a true 2% loss has an upper bound near 2.9% at n = 1,150). The old per-flag 2%
allowed up to ~20% total over ten flags and could not be shown at our sample sizes for a true rate above ~1%.
Research notes: research_notes/Vic trust test completeness/threshold_basis.md (private).

## First measurement under the new mark (population search, 1,149 CP/KP found at the TOI period; release flag set: v1
odd/even and secondary, LEO sinusoidal variable-star, per-transit centroid)
Total loss 79/1,149 = **6.88% (95% interval 5.69-8.23%) -> FAIL** (lower bound above 5%). Development part 7.02%, holdout 6.55%.
Under the old per-flag mark A4 was UNRESOLVED; summed over flags the loss is 3.5x the Kepler figure.

Revisit this mark after the completeness research report and once flags are re-tuned: whether 5% is the right bound, whether the
target should be met per SNR bin, and whether the repeat demotion (A2) and the CANDIDATE rule losses (A3) should share one
total-loss budget as Kepler's 1.93% does. Listed in VIC_STATE open threads and REVIEW_TRACEABILITY (RC-2026-12-24-05).
