# Blind calibration of Vic's screening (decision 0058), pre-registered 2026-12-23

**Question.** Of objects that the TESS Follow-up Observing Program has shown to be false positives, what share does Vic's full
pipeline grade as its highest screening tier (all criteria passed)? And what share of TFOP-confirmed planets does it pass?

**Sample** (`sample.preregistered.json`, SHA-256 64015ec1cc0741ce8ea4bcb21643e9fa800d117c8def4715c3d3c380011e2f9d, recorded
in the project's activity log before any star was run). ExoFOP TOI list; TFOPWG disposition CP or KP (60 planets) versus FP
(60 false positives); period 1-30 d; depth 300-5000 ppm; Tmag 9-12.5; one TOI per star; stars used by Vic's regression
benchmark excluded; random draw with numpy seed 20261223. Selection code: `select.py`.

**Blinding.** Each star is searched, reviewed, deep-checked and measured by the released pipeline as a new star would be: its
entries are removed from Vic's known-object list and every ExoFOP look-up returns nothing (so no TOI, CTOI, notes or archival
imaging reach any check). Labels are joined only after all grades are final.

**Primary metric.** Share of false positives graded top tier, excluding K1 (which reads the TOI catalogue), with a 95% Wilson
interval; reported with and without K2 (eclipsing-binary catalogue). **Secondary:** share of planets graded top tier; the stage at
which each object leaves the pipeline, for both groups.

**Commitment.** The result is published here whatever it is, together with every object's grades.
