# 0058: blind calibration of the screening on TFOP planets and false positives, pre-registered

Date: 2026-12-23. Status: adopted.
before any star was run, and published as `calibration/PROTOCOL.md`; it was never filed in this folder until the gap was found
on 2026-12-23 (with 0063, which had the same gap). This record transcribes the protocol and adds no criterion.

**Protocol (authoritative):** ops/publish/overlay/calibration/PROTOCOL.md (public: calibration/PROTOCOL.md). Sample
sample.preregistered.json, sha256 64015ec1cc0741ce8ea4bcb21643e9fa800d117c8def4715c3d3c380011e2f9d; 60 TFOPWG CP/KP planets and
60 TFOPWG FP, P 1-30 d, depth 300-5000 ppm, Tmag 9-12.5, seed 20261223.

**Blinding:** sample entries removed from known.csv and toi.csv, known_toi = 0, every ExoFOP look-up returns nothing
(m3/calib/calib_blind.py, in every deep-check process). Labels joined only after all grades are final.

**Primary metric:** share of false positives graded top tier, excluding K1, with a 95% Wilson interval; with and without K2.
Secondary: share of planets graded top tier; the stage at which each object leaves the pipeline.
Additionally (0062, I15): every outcome reported with the rule that decided it, with and without rules that read catalogue
membership. This is trust test B1 (0060); B2 repeats it on a fixed release with a new sample.

**Known limits:** K1 can read the NASA Exoplanet Archive (state/archive_check.json is keyed by signal id; checked 2026-12-23:
no id overlap between that file and the calibration's signals). K2 queries the online EB catalogue and cannot be blinded,
hence "with and without K2".

## Amendment 2026-12-23 (before the deep stage, before any label was joined)
Found while preparing the analysis: 15 of the first 73 reviews ended CAUTION, set only by the catalogue rule "very strong
giant-size signal that never became a TOI" (I15), which fires because blinding hid the TOI list. The runner deep-checked only
SHORTLIST/UPDATE, so the result "without catalogue rules" committed to in 0062 could not have been measured for them.
Changes to the calibration runner only (m3/calib/run.py; same in m3/calib0062/run.py), no threshold changed:
1. CAUTION whose only reason is that rule is deep-checked and graded too.
2. Before deep checks overwrite review statuses, the review-stage outcome of every review is frozen to
   state/review_stage_snapshot.json (sha256 logged). The primary result reads it: an object CAUTION at review is not top tier,
   whatever its later grade. The "without catalogue rules" result uses the later grade.
At the time of this amendment the analyst had seen review statuses and reasons, but no label.

## Amendment 2026-12-23 ~17:50 UTC (after the result; infrastructure only)

Six deep checks across 0058/0062 ended INCOMPLETE because TRICERATOPS waited on a stalled MAST/TESScut connection until the 30-min
kill. The calibration code gets one infrastructure change, `socket.setdefaulttimeout(300)` in tools/fpp.py (calib-code commit
after 8833ec7), so the existing download retries run; no rule or threshold changes. The six are retried and the results reported
next to the first run (~/m3/calib/retry/), with both shown.
