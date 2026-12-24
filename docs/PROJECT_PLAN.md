# Vic master manifest and project plan

Owner: R Carter. Maintained by Claude. Revision 1, 2026-12-23 06:55 UTC. Updated whenever a work item changes state, a decision is
adopted, or a result arrives. This file is the top of the document tree: when two documents disagree, the order below decides.

## 1. Master manifest (what governs what)

| # | Document | Governs | Updated when |
|---|---|---|---|
| 1 | CLAUDE.md (private working folder) | Working rules and hard rules (freeze, live root, publication, Zenodo hold, privacy) | R Carter changes a rule |
| 2 | **docs/PROJECT_PLAN.md** (this file) | Objective, milestones, work breakdown, order, dependencies, status | any work item changes state |
| 3 | docs/SYSTEMS_ENGINEERING.md | Requirements R1-R12, architecture, configuration, verification matrix, risk register, standards | milestone, release, freeze change, test result |
| 4 | docs/decisions/ (README index) | Every method or threshold change, with pass marks fixed before results | before the commit that cites it |
| 5 | docs/calibration/LOOP.md, loop_metrics.jsonl, LOOP_IMPROVEMENT.md | Per test: calibration set, result, root cause, research, remediation, improvement test, iteration; measured improvement per iteration (tools/loop_report.py) | every result |
| 7 | docs/PENDING_DECISIONS.md | Switches built but off, and what each waits for | a switch is built, trialled or adopted |
| 8 | docs/LESSONS_LEARNED.md | Every failure, wrong diagnosis or surprise, with where it is now enforced | the same turn |
| 9 | docs/calibration/*.md, docs/gate/ | Result files of calibrations and gates | when a run ends |
| 10 | state/trust_status.json (live root) | Recorded outcome of each of the 17 trust tests | a test is measured |
| 11 | VIC_STATE.md (private) | Live ledger: running jobs, how to check them, latest decisions | before any long job, on every change |
| 12 | activity log (live root) | One line per job, change, candidate, grade, error | always |
| 13 | reports/ and research_notes/ (private) | Cited research behind decisions | each research round |

Copies of 3, 8 and this file are mirrored to the private working folder. Nothing in this tree is public until exported from a gated
commit through the scrubber.

## 2. Objective and exit criteria
Objective: earn trust (decision 0060). Production stays frozen until the trust standard's stages pass. Outcomes are judged by
decision 0069 (PASS / FAIL / UNRESOLVED on 95% bounds). Science value (SV1-5) is measured alongside.

| Milestone | Exit criteria | Unlocks | Status |
|---|---|---|---|
| M-A Search trustworthy | A1-A6 PASS on the benchmark and flow calibration | hunt resumes | in progress: A5, A6 pass; A1, A2 met, not recorded; A3, A4 FAIL |
| M-B Grading trustworthy | B1 published, B2 PASS, B3, B4 PASS, B5 built | review, deep, grading resume | B1 running; B3 FAIL; B5 blocked (Zenodo hold) |
| M-C Candidate evidence | C1-C6 per candidate, independent review | that candidate may be published | C1, C3 tools built; C4 measured; C2, C5, C6 open |

## 3. Work breakdown (status at revision date)
Each item has a decision record where it changes method; each change runs development set -> trial gate -> independent validation.

### W1 Calibration runs (top priority; run in parallel with everything)
| ID | Item | Status | Next | Depends on |
|---|---|---|---|---|
| W1.1 | 0058 blind calibration of release 45ba016 (B1) | deep stage 22/76; early measurement overlaps | chain -> RESULT_0058.md -> record B1 | - |
| W1.2 | 0062 EB (60) and FA (71) blind tests | search, review done | deep after W1.1 (TRICERATOPS memory) | W1.1 |
| W1.3 | 0063 flow calibration (1,050 copies) | DONE: F2, F4 FAIL; F3b, F5 pass | rerun after W2 fixes | W2 |
| W1.4 | A5 at a resolvable size (>= 2,000 scrambled copies, inverted separate) | planned (0069) | design + pre-register | - |
| W1.5 | B2 second blind run | not started | after M-A fixes pass their gates | W2, W3 |
| W1.6 | Flow simulation v2: physical binary population (mass ratio, radius, temperature, isotropic inclination, dilution), results per scenario (L20) | planned | decision record, then rerun with W1.3 | - |
| W1.7 | Catch rate on real binaries: Vic flags on TESS EB catalogue stars (Prsa 2022) | planned | pre-register a sample | - |

### W2 Search and vetting architecture (from research round 1, ranked)
| ID | Item | Decision | Status | Next |
|---|---|---|---|---|
| W2.1 | Detrending: adaptive biweight judged on vetting | 0070 | validation mark 1b FAIL (FP flags 118 -> 111): not adopted | next: biweight for the search light curve only, flags on production LC (new decision) |
| W2.2 | Replace SDE >= 8 with the full LEO false-alarm suite | 0071 | dev PASS on biweight (null 4 -> 2/2000, CP/KP 245 -> 254, inj 89 -> 95); re-measure on production detrending + trial gate running (~21:00 UTC) | then validation draw, regression gate |
| W2.3 | Replace odd/even, secondary, variable-star flags (red-noise errors, look-elsewhere thresholds, exemptions) | 0067 | dev: LEO odd/even better; LEO secondary worse on current detrending; sine test weaker catch | judge after W2.1; validation draw bd59a8f5 |
| W2.4 | Split false-alarm from false-positive tests; FP-flagged strong signals still reach review and pixel tests; epoch-based repeat rule | 0072 (to file) | scoped (L17) | file record, build behind switch |
| W2.5 | Pixel tests before deep: centroid with error floor, aperture-size depth | 0073 (to file) | open | after W2.4 |
| W2.6 | Ranking before TRICERATOPS; TRICERATOPS only on survivors | 0074 (to file) | open | after W2.5 |
| W2.7 | Combined trial gate of adopted W2 changes (losses chain, I23) | - | - | after each passes alone |

### W3 Truth sets
| ID | Item | Status | Next |
|---|---|---|---|
| W3.1 | Locked confirmed-planet (CP/KP) test set with 2-min data, disjoint from 0066 and 0067 draws | planned (0069 A4) | pre-register |
| W3.2 | Benchmark positives = CP/KP only; PCs unlabelled; splits by star | planned (I20) | decision record |

### W4 Candidate evidence (C tests)
| ID | Item | Status | Next |
|---|---|---|---|
| W4.1 | C1 physical fit | converges (DE moves); b biased low at 10-min cadence | 2-min cadence study running; research round 2 |
| W4.2 | C3 transit-level | detrender agrees 7/7; O-C untested 7/7 (low per-transit SNR) | research round 2 (low-SNR timing) |
| W4.3 | C4 TRICERATOPS 20 runs | 7/7 meet thresholds; on sheets | calibrate TRICERATOPS via 0062 TRI |
| W4.4 | C2 pixel tests | partial | with W2.5 |
| W4.5 | Vetting sheet rebuild (8 sheets) | waiting for next gate | after release |

### W5 Assurance and openness
| ID | Item | Status | Next |
|---|---|---|---|
| W5.1 | B3 rebuild packages from next release; render-from-record test | FAIL recorded | next release |
| W5.2 | B4 checker in CI | built | add to CI |
| W5.3 | B5 claims monitor | blocked (Zenodo hold) | build when hold lifts |
| W5.4 | C5 manifest + regeneration script | open | write |
| W5.5 | C6 blinded reviewer agents + outside human sign-off | open | after next export |
| W5.7 | Re-review 37 orphaned reviews | queued | next release |
| W5.10 | Deep-stage robustness: TRICERATOPS cutouts straight from the TESScut API (MAST portal hangs; stack dump), K2 parsing fix, calib labels | done 887b784, 95e4bcd | retries of 6 INCOMPLETE running |
| W2.8 | Deep dispositions by TRICERATOPS zones | 0075 | proposed; judged on B2 | - |
| W2.9 | Search-stage centroid flag from per-transit shifts | 0076 | dev marks 1-2 PASS (CP/KP 3 -> 5, FP catch 7 -> 31, flux-only injections 9 -> 0); validation running | trial gate |
| W2.10 | Difference image per transit (defect) + offset rule with 2.5" floor, 3 outcomes | 0077 | defect fixed df75d05 (4/4 demoted planets cleared offline); rule proposed | SG1 NEB catch sample + CP/KP sample, pre-register |
| W5.11 | B3 report fields: re-render stored REPORT.md (tools/rebuild_reports.py), re-review 3 pre-0059 fits, regenerate or retire 2 packages orphaned by the 12-21 wipe | B3 | snapshot 0 -> 192/197 | release step W7 (live write) |
| W5.9 | CPU budget: ops/cpu_budget.sh caps maths threads (OpenBLAS and numba started 24 per process; load 43, CPU pressure 21-34%); admission rule; budget: gate 8, TRICERATOPS 2 slots, benchmark 6 x 1, tests/fits 2 | applied to new launches (0070 dev shards, gate template); running 0058/0062 chains keep defaults (scripts not edited while running) | measure before/after: CPU pressure, deep min/lead (baseline 5.7 with 2 slots), gate wall (normal ~26 min), benchmark objects/h (baseline ~260) |
| W5.8 | tools/doc_check.py: cited decisions exist, all indexed, mirrors identical | built; found 10 unindexed records (fixed) | run on every doc change; add to gate and CI |

### W6 Research loop
| Round | Topics | Status |
|---|---|---|
| R1 | Professional methods for all 17 tests; pipeline order | DONE (reports/Vic trust tests professional methods.md) |
| R2 | C1 fit degeneracy and cadence; shallow-secondary binaries; low-SNR timing; judging detrending changes | DONE; assessed in LOOP (C1, C3, F4) |
| R3 | Next gaps after R2 remediations are measured | after 0070 result and C1 2-min study |

### W7 Next gated release (v4-report-fix -> gate -> deploy; freeze holds)
Contents so far: deep-stage fix 02af321, location stop e52e74c, gate-wait fix d26cc0b, loss accounting, m0009 trigger, flowcal,
C1/C3 tools, sheet TRICERATOPS summary, report fixes. Plus any W2 switch that passes its gates. Then rebuild packages (W5.1) and
sheets (W4.5), export to GitHub (gated).

Release candidate switch list (status 20:32 UTC; a switch enters only after its own trial gate passes):

| Switch | Decision | Validation | Trial gate | Enters W7 |
|---|---|---|---|---|
| leo_fa_gate (SDE -> LEO FA tests) | 0071 | production re-measure PASS; independent D2 on 0080 draw running | PASSED | after independent D2 |
| centroid_per_transit + centroid_source_offset | 0076 + 0080 | PASS (CP/KP 0/186) | running | if gate passes |
| leo_variable_star | 0067 | ADOPT (CP/KP 7.1% -> 1.0%) | queued after 0080 | if gate passes |
| flags_red_noise (odd/even, secondary) | 0081 | ADOPT (5->3, 7->2 of 186) | queued after 0067 | if gate passes |
| diffimg_rule_0077 (+ CHECK_PIXELS hold) | 0077 | v2 failed planets; v3 graded run going | not yet | if v3 passes |
| detrend_biweight_adaptive / biweight_search_only | 0070 / 0078 | 0070 FAIL; 0078 measuring | - | only if 0078 passes |
Then one combined regression gate with every entering switch on (interactions are not tested by single-switch gates), deploy,
W5.11 (B3 rebuild), and B2 on the new release (sample pre-registered, sha256 a33dfc84).

## 4. Order and critical path
Critical path to M-A: W2.1 -> (W2.2, W2.3 on the new detrending) -> W2.7 combined gate -> real gate records A1-A4 -> W1.3 flow rerun.
In parallel: W1.1/W1.2 calibrations (baseline of the current engine; no new blind set is spent until W2 passes, per research R1),
W4 candidate evidence, W5 assurance, W6 research. Only one gate runs at a time; TRICERATOPS jobs are limited by memory (2 slots).

## 5. Revision log
| Rev | Date (UTC) | Change |
|---|---|---|
| 1 | 2026-12-23 06:55 | Created: master manifest, milestones, work breakdown W1-W7, critical path. |
