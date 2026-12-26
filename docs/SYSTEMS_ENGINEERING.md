# Vic systems engineering document (living)

Owner: R Carter. Maintained with AI assistance. **Updated at every milestone, release, freeze change and test result.** Each update
adds a line to section 9. Read this before deciding direction; it overrides older notes where they disagree.

Revision 5, 2026-12-23 06:58 UTC. System state: **FROZEN** (decision 0060). The plan and the document tree are in
docs/PROJECT_PLAN.md (master manifest); per-test calibration status is in docs/calibration/LOOP.md.

## 1. Mission
Find periodic transit signals in public TESS data and report only candidates whose evidence a professional astronomer can check,
reproduce and trust. **Trust comes before count and before speed.** A candidate we must later withdraw costs more than one we never report.

## 2. Requirements (each traced to a test in section 5)
| ID | Requirement | Source |
|---|---|---|
| R1 | The search keeps every signal it finds at the right period unless a measured, validated check rejects it | 0060 A |
| R2 | False alarms from noise stay at or below the measured baseline | 0011, 0060 A5 |
| R3 | In blind, pre-registered tests the top tier's rate of known false positives has a 95% upper bound <= 5% (was "admits none"; restated by 0069) | 0058, 0060 B, 0069 |
| R4 | Every printed number is the quantity the deciding check used | 0059, 0060 B3 |
| R5 | Every artefact about a candidate refers to the same signal (id, period, depth) | 0060 B4 |
| R6 | Public records track the current standard; disagreements raise an alert | 0060 B5 |
| R7 | A public candidate carries TFOP-grade evidence (physical fit, pixel tests, transit gallery, 20-run FPP) | 0060 C, outside review 2026-12-22 |
| R9 | No method or threshold change without a decision record, a gate on the exact commit, and the operator's yes | 0008, standing rules |
| R10 | A gate cannot pass in degraded mode (required service missing) | 0060 A6 |
| R11 | Completeness and false-alarm rates are measured and published, never claimed | 0011 |
| R12 | Science value (TSM/ESM, RV K, brightness, regime) is reported for every candidate | R Carter 2026-12-22 |

## 3. Architecture (as built, live release 45ba016)
1. **Feed:** ranked star queue (targets table). 2. **Hunt:** download (MAST 2-min SPOC, TESS-SPOC FFI) -> detrend -> GPU BLS ->
   vet flags -> verdict (CANDIDATE gate = rule C, decision 0013). 3. **Review:** trapezoid fit, sector consistency, Gaia DR3
   neighbours, known objects -> SHORTLIST / reject. 4. **Deep:** ExoFOP, verification, 2-min difference image, TRICERATOPS (memory
   slots, 0057) -> STRONG. 5. **Package:** outbox folder (data, evidence, report). 6. **Measure:** A2 full-frame difference image,
   D3 false-alarm test, S5 secondary FAP, RUWE. 7. **Grade:** evidence standard (18 criteria) -> tiers; scoreboard; dashboard.
8.
External services: MAST (data), Gaia archive (flaky; not on the critical path, 0050), ExoFOP, NASA Exoplanet Archive, Zenodo, GitHub.
Operations: one systemd service (supervisor + workers), releases as git worktrees, gate per release, activity log, backups.

## 4. Configuration management
Code: v4-next -> branch per change -> decision record -> gate -> deploy (releases/<sha>, `current` symlink). Live: 45ba016 (gated,
deployed 2026-12-23). Pending gate: v4-report-fix (deep-stage fix, location stop, loss accounting, m0009, C1/C3 tools; see plan W7).
Calibrations run on /opt/vic/calib-code (45ba016 + deep fix only). Public code: export of a gated commit through m3/public/export.py.
Data: /var/lib/vic (live), trial roots for gates, ~/calib-root for calibration. Never test on the live root.

## 5. Verification matrix
| Req | Test | Criterion | Status 2026-12-24 20:00 UTC (live e92fa4f; v5.1 gate running) |
|---|---|---|---|
| R1 | A1 loss accounting | every loss has a cause | **PASS** (39/39, A1_LOSS_e92fa4f.md) |
| R1 | A2 self-demotion | 0 confirmed planets self-demoted | **FAIL** (TOI-1916.01); fix 0097 in population run |
| R1 | A3 strong signals kept / A3b rate | 0099 | A3 **FAIL** (421.02 fix 0100 pending; 4512.01 cause shown, 0102 proposed); A3b **PASS** 96.8% (lower 95.8%) |
| R1 | A4 total planet loss | 0091: upper bound <= 5% | **PASS** on vet flags 2.99% (upper 3.88%); 0102 proposes adding the LEO gate: 4.59% (upper 5.66%) = UNRESOLVED |
| R2 | A5 scrambled/inverted | 0069 | **PASS** |
| R3 | B1 blind calibration | top-tier FP upper <= 5% | **PASS** (0/60, upper 4.87%; public cabb8f0) |
| R3 | B2 release calibration | same, partially unblinded (L39) | **RUNNING** (deep stage, 8 of ~70) |
| R4 | B3 report fields | 0 mismatches | live 146/148 (two packages await the v5.1 render fix; 148/148 on a snapshot rendered with it) |
| R5 | B4 record correlation | 100% | packages **148/148** after retiring 47 superseded duplicates; public records 14/16 until the export with v5.1 sheets |
| R7 | C1 physical fit | 0098 marks | **RUNNING** (fresh draw on the second machine, 15/17 converged so far; 0103 candidate ready) |
| R7 | C2 pixel tests | 0077/0082 + FFI 0016 on sheets | sheets rebuilt with FFI positions and errors; 3 being redone |
| R7 | C3 transit-level | 0084, amendment 1 | held-out grade on D1 injections armed |
| R7 | C4 TRICERATOPS | >= 20 runs | 7/7 GOLD meet; rule 0101 in v5.1 |
| R7 | C5 open and clean | reproducible from public files | reproduce.py 9/9; goes public with the v5.1 export |
| R7 | D1 injection completeness | 0092 | run on the pre-v5 set = development (L51); repeat on the release candidate |
| R8 | scrub_package, export scan | 0 hits | **PASS** (cabb8f0) |
| R9 | gate + decision record | always | PASS |
| R10 | A6 | <= 5% reviews degraded | **PASS** |
| R11 | gate five numbers | published | PASS (README, reproduce.py) |
| R12 | science_value.py | every candidate | PARTIAL |

## 6. Milestones (entry -> exit)
| M | Exit criteria | Unlocks | Status |
|---|---|---|---|
| M-A | R1, R2, R10 pass on the benchmark and flow calibration (0060 A) | hunt resumes | in progress (plan W2) |
| M-B | R3 (B1 published, B2 passed), R4, R5, R6 | review, deep, grading resume | waiting on M-A |
| M-C | R7, R8 per candidate, independent review | that candidate may be published | waiting on M-B |

## 7. Risks and issues register
| # | Issue / risk | Impact | Status / action |
|---|---|---|---|
| I1 | Mask residual demotes a real planet (analyze.py) | planets lost | fix in development (M-A) |
| I2 | Rule C requires SDE >= 8; SDE falls with more sectors | strong planets lost | alternatives tested on benchmark (M-A) |
| I3 | Vetting flags (secondary, odd/even, duration, centroid) reject known planets | planets lost, unknown FP effect | measure each flag (A4) |
| I4 | Report printed unreliable density ratio | misleading public numbers | fixed 0059, awaiting gate; 197 reports to regenerate |
| I5 | Sheet used another package on the same star | wrong numbers | fixed |
| I6 | Gate passes with Gaia down | false confidence | A6 in gate.py (45ba016) |
| I7 | GOLD never calibrated against false positives | unknown reliability | calibration B1/B2 |
| I8 | Published record 25472008 fails S5 | public error | correction ready, operator publishes |
| I9 | Zenodo records restricted (0 public files) | unusable records | open versions after M-C |
| I11 | Target "10 GOLD" (0041 T1) rewards count over trust | pressure to overclaim | **closed**: retired by 0061; dashboard tracks the trust standard |
| I12 | Gaia archive unreliable | degraded reviews | cache + breaker (0056); A6 |
| I13 | Depths biased low: Vic / TOI median 0.88 on 58 recovered calibration planets | radii ~6% small | investigate (fit model vs detrending) before any public radius |
| I14 | Period error bars overconfident: 8 of first 12 within 3 sigma (expect ~12) | uncertainties not honest | PAR test (0062) on the full set; fix error model |
| I15 | Review rule "giant signal that never became a TOI" reads catalogue membership; fires on blinded stars | calibration bias | report outcomes per deciding rule, with and without catalogue rules (0062) |
| I16 | Odd/even flag (vet.py: >4 sigma and >20% depth difference) dates from v1 with no source or decision record; flow smoke: a simulated odd/even binary (depth ratio 0.74, ~2.2 sigma) reached SHORTLIST with no reason | binaries pass review | measure catch rate vs SNR in flow calibration (0063 F4); any change by its own decision record, tested on a different sample |
| I17 | flowcal gate-wait used `pgrep -f`, matched a shell note and stalled the run with no output | silent stall | **closed**: argv match (d26cc0b), tested both ways |
| I18 | Release 45ba016 deep stage crashed on every new lead (variable shadowing from 0057); neither the gate (no deep stage) nor production (frozen) exercised it | deep checks silently absent | **closed** 2026-12-23: tests/test_deep_run_one.py drives deep.run_one stage 1+2 (fails on 45ba016, passes on 02af321); the gate's unit-test step runs it |
| I19 | Decision records 0058 and 0063 were cited but never filed | method not traceable | **closed**: filed 2026-12-23, 0058 marked as filed late |
| I20 | The regression benchmark's 210 known planets are 73% unconfirmed TFOPWG PC (153 PC, 28 CP, 28 KP, 1 APC); 0065 found binary evidence on 3 of them | A1-A4 count possible false positives as lost planets; fixes tuned on them can erase binary evidence | open: A4 re-founded on TFOP CP/KP + FP (0066); 0064 judged on CP/KP only; confirmed-planet set for A1-A3 planned (0067) |
| I21 | B3: 195 of 197 stored packages print the density row from rho_ratio (unreliable, 0059) instead of the deciding rho_max_ratio; source code fixed in 0059, stored packages never regenerated (none published) | a reader of a package sees a number no check used | open: regenerate every package from the release that passes the next gate; B3 audit (tools/correlate.py, B3=1) runs on every package |
| I22 | A manual clean-up on 2026-12-21 deleted reviewed signal rows: 37 reviews (2 packages) lost the source of their vetting numbers | records not traceable (B4) | prevention done: DB trigger m0009 refuses to delete a reviewed signal (test); repair of the 37: re-review on current signals at the next release |
| I23 | The losses form a chain: search (variability) -> flags (white-noise, untrialled) -> SDE rule. Each fix alone shows no gain on confirmed planets (0064 trial: found planets stopped by flags and SDE) | single-fix trials understate value, and could reject good fixes | open: judge 0064 + 0067 + 0068 together as well as alone (0068 plan) |

## 8. Current measured baseline (release 45ba016; flow 0063)
Injection completeness at expected SNR >= 9: 0.585. Scrambled false candidates: 4.1 per 1,000 copies; inverted 0 per 100.
Known TOIs on benchmark: 195 found, 149 kept, of 210. Speed: ~9,000 stars/h. Internal tiers (not endorsed while frozen):
GOLD 7, provisional 7, SILVER 63, BRONZE 71. Calibration search stage: 48/60 planets, 25/57 false positives reach CANDIDATE. Flow 0063 (150 hosts): injected planets
at SHORTLIST 27/300 (9.0%), found at their period 47/300; binaries at SHORTLIST: secondary 28/148, odd/even 3/148, grazing 0/150.

## 10. Standards we follow (tailored) and the gaps against them
Tailoring rule: we are a very small entity (one person, AI-assisted) building non-critical research software, so we tailor the
full standards the way ISO/IEC 29110 tailors ISO/IEC/IEEE 15288 for VSEs: keep every process, scale the paperwork. Documentation,
logging and verification are never tailored away (NASA's software-assurance rule: scaled by size, never removed).

| Standard | What it asks | Vic today | Gap / action |
|---|---|---|---|
| ISO/IEC/IEEE 15288 via ISO/IEC 29110 (SE lifecycle) | requirements, architecture, verification, configuration management, project assessment | this document (rev 1-2), decision records, gates | **G1** done in repo (ops/, 31 tests, d517762); cron switches to the release copy after deploy |
| IEEE 1012 (V&V) | verification independent of the developer: technical, managerial, financial | builder and verifier are the same (AI + operator) | **G2** independent review: fresh reviewer agents that see only the public artefacts and a published checklist; a human outside reviewer before any public candidate (0060 C6) |
| OpenSSF Best Practices (passing badge) | public repo, issue tracker, licence, contribution and security policy, automated tests, version tags, release notes | repo, MIT licence, issues on, tests | **G3** files written (CI: tests, lint, gitleaks, privacy scan; contributing, security via GitHub private reporting, conduct, changelog 4.0.0a1); go public with the next gated export |
| JOSS / pyOpenSci review checklists | installable, documented API, automated tests in CI, statement of need, AI-use disclosure, performance claims verified | AI disclosure, README with measured numbers | **G4** pyproject added; API docs still missing |
| Ten simple rules (robust / reproducible research software) | version everything, record provenance, automate, test, make results re-runnable | PROV records per run, gates, decision records | **G5** public numbers not yet reproducible by a script from public files (0060 C5) |
| Logging | one format, every job, machine-readable, plus a human summary | activity log (human); per-worker logs; PROV JSON | **G6** done in repo: actlog also writes activity.jsonl; ops/jobrun records start/end/exit/duration in jobs.jsonl (tested); cron to use jobrun after deploy |

### Process slip recorded
2026-12-23: the first public GitHub snapshot (export of 89d42c5) was published before that commit passed the gate. Rule from now on:
the public repository is updated only from a commit with a passed gate record.

**Personas.** Research on LLM role prompts finds that personas do not improve factual accuracy and can lower it (Wharton
Prompting Science Report 4, 2025; Pei et al., arXiv 2311.10054). What does help is what IEEE 1012 asks for: independence.
So reviews here use **checklist roles, not costumes**: each reviewer is a fresh agent with no access to the builder's
reasoning, given only the public artefacts and one published checklist (JOSS reviewer, OpenSSF auditor, TFOP vetter,
systems-engineering auditor). Findings become public GitHub issues and entries in section 7.

## 9. Revision log
| Rev | Date (UTC) | Change |
|---|---|---|
| 1 | 2026-12-23 03:45 | Created. Freeze (0060) in force; verification matrix shows R1, R4-R6, R10 failing. |
| 2 | 2026-12-23 04:30 | Section 10: standards and gaps G1-G6; review by independent checklist agents instead of personas. |
| 3 | 2026-12-23 05:20 | 0061 adopted (GOLD-count target retired; dashboard tracks trust standard, freeze banner). G1 done, G3/G4 files written, A6 in gate; gate on 45ba016 started. 20-run TRICERATOPS: 5 of 7 GOLD-era candidates FPP 0.0014-0.0090. Slip: ungated public export. |
| 4 | 2026-12-23 06:10 | 0062 calibration suite pre-registered (EB, FA, PAR, TRI). Blinding leak found (I15). Early PAR: I13 depth bias, I14 overconfident period errors. G6 logging built. |
| 5 | 2026-12-23 06:58 | Master manifest and plan (docs/PROJECT_PLAN.md); live release 45ba016; verification matrix refreshed (A4 FAIL, B3 FAIL, B4 197/197, A6 PASS, flow 0063 results, C1/C3/C4); 0069 bounds rule; loop register. |
| 6 | 2026-12-24 20:00 | Verification matrix refreshed for v5 (5 of 16 trust tests pass); B3 live step, 47 duplicates retired, public push cabb8f0; 0101-0103 in progress. |
