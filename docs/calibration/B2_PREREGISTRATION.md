# Trust test B2: pre-registration (2026-12-23 ~20:07 UTC)

Sample: ops/calibration/sample_b2.preregistered.json, sha256 a33dfc8454ca4c20de573e3d05465077bffa8a33c88bca2a036ab34cc3c83545,
drawn by ops/calibration/select_b2.py = the 0058 selection rules (ExoFOP TOI list, TFOPWG CP/KP vs FP, P 1-30 d, depth 300-5000 ppm,
Tmag 9-12.5, one TOI per star) with seed 20270102 and with every earlier pre-registered sample excluded besides the gate benchmark.
Drawn now, before any further sample, so later development draws cannot use these stars.

Result of the draw: 60 TFOP false positives, **44 confirmed planets** (the eligible CP/KP pool under these rules is exhausted after
the earlier samples; reported as drawn, not topped up with other rules).

Pass mark (decision 0069): top-tier rate of TFOP false positives (K1 excluded), one-sided 95% upper bound <= 5% -> needs 0 of 60.
Reported with it: planet top-tier rate with its 95% interval, stage outcomes for both groups.
Runs on the fixed release (the next gated release containing the 0058 defect fixes) with the 0058 blinding protocol
(own TOI removed from the known list, ExoFOP look-ups blank, archive_check removed). No label is looked at before the grade.

## Blinding leak found before the run (2026-12-24 05:45 UTC)
The decision 0083 population (created 21:09 UTC, an hour after this sample) did not exclude this sample: all 104 B2 objects are
in it (development part 41 FP + 32 CP/KP; holdout 19 FP + 12 CP/KP). Since then, aggregate results that include these objects
were used: A4 flag variant loops and holdout reads, C2/C3 population checks, and the 0087 population run (B2's FPs among the
FP arm). No B2 object's top-tier outcome (the B2 quantity, which needs review, deep and grading) has been produced or seen,
and the object-level blinding of the protocol (own TOI removed, ExoFOP blank, archive_check removed) is unaffected. But the
release's rules were developed with data that include these objects, so B2 is no longer fully independent of development.
What will be done (decided before any B2 result): B2 runs as pre-registered and is reported as "partially unblinded (aggregate
development exposure)", with the holdout-part subset (19 FP + 12 CP/KP, exposed only through flag-rate holdout reads) shown
separately. A fully blind repeat needs TFOP dispositions made after 2026-12-23 21:09 UTC (new FPs), drawn then. Lesson L39.

"run it now labelled partially unblinded, blind repeat later": B2 runs on the release as pre-registered and is reported as
**partially unblinded (aggregate development exposure)**, holdout subset shown separately. A fully blind B2 repeat (B2b) is drawn
from TFOP dispositions made after 2026-12-23 21:09 UTC when at least 59 new eligible false positives exist.

## Execution change (2026-12-24 ~22:00 UTC; parallelism only, no method change)
TRICERATOPS runs are dispatched by ~/m3/tri_wrap.sh: one run at a time on the second machine (same code e92fa4f, same pinned
TRICERATOPS environment, the decision-0009 patched package copied across: marginal_likelihoods.py sha256 f04bcc0f..., recorded in
every result file), the rest locally (at most 2, >= 10 GB free as decision 0057). Equivalence check on a finished B2 lead
(TIC 26078330): remote FPP 0.0763 +/- 0.0087 vs local 0.0775; NFPP 3.07e-2 vs 3.06e-2 (within run-to-run scatter). The deep stage's
own slot count was raised from 2 to 4 (b2-code/config/ops.toml; the wrapper enforces the local memory budget). 4 deep workers.

## Execution note (2026-12-25 04:17 UTC, no label read)
The measure step was rerun twice for execution faults, not for any result: (1) all 65 objects were refused by the provenance guard
because a TRICERATOPS slot setting had been edited inside the frozen code folder (L59; setting restored); (2) the rerun crashed on a
1 h D3 timeout under load after A2 and S5 completed. Second rerun uses measure_b.py (timeout logged and the run continues, 2 h limit,
FAP_WORKERS per decision 0051, which gives the same result) and starts after the v5.2 gate. Grading and analysis code unchanged.
