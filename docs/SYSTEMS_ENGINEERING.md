# Vic systems engineering document (living)

Owner: R Carter. Maintained with AI assistance. **Updated at every milestone, release, freeze change and test result.** Each update
adds a line to section 9. Read this before deciding direction; it overrides older notes where they disagree.

Revision 2, 2026-12-23 04:30 UTC. System state: **FROZEN** (decision 0060).

## 1. Mission
Find periodic transit signals in public TESS data and report only candidates whose evidence a professional astronomer can check,
reproduce and trust. **Trust comes before count and before speed.** A candidate we must later withdraw costs more than one we never report.

## 2. Requirements (each traced to a test in section 5)
| ID | Requirement | Source |
|---|---|---|
| R1 | The search keeps every signal it finds at the right period unless a measured, validated check rejects it | 0060 A |
| R2 | False alarms from noise stay at or below the measured baseline | 0011, 0060 A5 |
| R3 | The top tier admits no known false positive in a blind, pre-registered test | 0058, 0060 B |
| R4 | Every printed number is the quantity the deciding check used | 0059, 0060 B3 |
| R5 | Every artefact about a candidate refers to the same signal (id, period, depth) | 0060 B4 |
| R6 | Public records track the current standard; disagreements raise an alert | 0060 B5 |
| R7 | A public candidate carries TFOP-grade evidence (physical fit, pixel tests, transit gallery, 20-run FPP) | 0060 C, outside review 2026-12-22 |
| R9 | No method or threshold change without a decision record, a gate on the exact commit, and the operator's yes | 0008, standing rules |
| R10 | A gate cannot pass in degraded mode (required service missing) | 0060 A6 |
| R11 | Completeness and false-alarm rates are measured and published, never claimed | 0011 |
| R12 | Science value (TSM/ESM, RV K, brightness, regime) is reported for every candidate | R Carter 2026-12-22 |

## 3. Architecture (as built, release 2e15cd4)
1. **Feed:** ranked star queue (targets table). 2. **Hunt:** download (MAST 2-min SPOC, TESS-SPOC FFI) -> detrend -> GPU BLS ->
   vet flags -> verdict (CANDIDATE gate = rule C, decision 0013). 3. **Review:** trapezoid fit, sector consistency, Gaia DR3
   neighbours, known objects -> SHORTLIST / reject. 4. **Deep:** ExoFOP, verification, 2-min difference image, TRICERATOPS (memory
   slots, 0057) -> STRONG. 5. **Package:** outbox folder (data, evidence, report). 6. **Measure:** A2 full-frame difference image,
   D3 false-alarm test, S5 secondary FAP, RUWE. 7. **Grade:** evidence standard (18 criteria) -> tiers; scoreboard; dashboard.
8.
External services: MAST (data), Gaia archive (flaky; not on the critical path, 0050), ExoFOP, NASA Exoplanet Archive, Zenodo, GitHub.
Operations: one systemd service (supervisor + workers), releases as git worktrees, gate per release, activity log, backups.

## 4. Configuration management
Code: v4-next -> branch per change -> decision record -> gate -> deploy (releases/<sha>, `current` symlink). Live: 2e15cd4.
Pending gate: v4-report-fix (0059 reporting fix, 0060 standard). Public code: export of a gated commit through m3/public/export.py.
Data: /var/lib/vic (live), trial roots for gates, ~/calib-root for calibration. Never test on the live root.

## 5. Verification matrix
| Req | Test | Criterion | Status 2026-12-23 |
|---|---|---|---|
| R1 | A1 loss accounting, A2 self-demotion, A3 strong signals, A4 flag accuracy | 0060 A | **FAIL**: benchmark loses 61 of 210 known planets (21 below SNR/SDE, 15 not found, 23 by flags); calibration: 12 of 14 planet misses found at right period but gated WEAK |
| R2 | A5 scrambled/inverted copies | <= 4.1 / 1,000 and 0 / 100 | baseline met at 2e15cd4 |
| R3 | B1/B2 blind calibration | 0 FP at top tier | **RUNNING** (B1 review stage) |
| R4 | B3 report-field test | 0 mismatches | **FAIL** found: density ratio (fixed in 0059, not gated); test not yet written |
| R5 | B4 correlation check | 100% consistent | **FAIL** found: vetting sheet read wrong package (fixed); automated check not yet written |
| R6 | B5 published-claims monitor | alert on disagreement | **NOT BUILT**; 25472008 went stale undetected |
| R7 | C1-C6 | per candidate | **PARTIAL**: vetting sheets, 20-run FPP running; fit, aperture, gallery, O-C, independent review missing |
| R8 | scrub_package, export scan | 0 hits | **PASS** for GitHub and the 25472008 correction |
| R9 | gate + decision record | always | PASS since 0012 incident |
| R10 | A6 | <= 5% reviews degraded | **FAIL**: last gate 166/168 reviews without Gaia |
| R11 | gate five numbers | published | PASS (README) |
| R12 | science_value.py | every candidate | PARTIAL (script, not in pipeline or dashboard) |

## 6. Milestones (entry -> exit)
| M | Exit criteria | Unlocks | Status |
|---|---|---|---|
| M-A | R1, R2, R10 pass on the benchmark (0060 A) | hunt resumes | in progress |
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
| I6 | Gate passes with Gaia down | false confidence | A6 rule to implement |
| I7 | GOLD never calibrated against false positives | unknown reliability | calibration B1/B2 |
| I8 | Published record 25472008 fails S5 | public error | correction ready, operator publishes |
| I9 | Zenodo records restricted (0 public files) | unusable records | open versions after M-C |
| I11 | Target "10 GOLD" (0041 T1) rewards count over trust | pressure to overclaim | **open decision for R Carter**: retire or replace with quality targets |
| I12 | Gaia archive unreliable | degraded reviews | cache + breaker (0056); A6 |

## 8. Current measured baseline (release 2e15cd4)
Injection completeness at expected SNR >= 9: 0.585. Scrambled false candidates: 4.1 per 1,000 copies; inverted 0 per 100.
Known TOIs on benchmark: 195 found, 149 kept, of 210. Speed: ~9,000 stars/h. Internal tiers (not endorsed while frozen):
GOLD 7, provisional 7, SILVER 63, BRONZE 71. Calibration search stage: 48/60 planets, 25/57 false positives reach CANDIDATE.

## 10. Standards we follow (tailored) and the gaps against them
Tailoring rule: we are a very small entity (one person, AI-assisted) building non-critical research software, so we tailor the
full standards the way ISO/IEC 29110 tailors ISO/IEC/IEEE 15288 for VSEs: keep every process, scale the paperwork. Documentation,
logging and verification are never tailored away (NASA's software-assurance rule: scaled by size, never removed).

| Standard | What it asks | Vic today | Gap / action |
|---|---|---|---|
| ISO/IEC/IEEE 15288 via ISO/IEC 29110 (SE lifecycle) | requirements, architecture, verification, configuration management, project assessment | this document (rev 1-2), decision records, gates | **G1** ops scripts (m3/, scoreboard/, calibration, scrubber, Zenodo tools) are outside version control: move into the repo, gated like the code |
| IEEE 1012 (V&V) | verification independent of the developer: technical, managerial, financial | builder and verifier are the same (AI + operator) | **G2** independent review: fresh reviewer agents that see only the public artefacts and a published checklist; a human outside reviewer before any public candidate (0060 C6) |
| OpenSSF Best Practices (passing badge) | public repo, issue tracker, licence, contribution and security policy, automated tests, version tags, release notes | repo, MIT licence, issues on, tests | **G3** no CI, no CONTRIBUTING / SECURITY / CODE_OF_CONDUCT, no tags or releases, stale CHANGELOG |
| JOSS / pyOpenSci review checklists | installable, documented API, automated tests in CI, statement of need, AI-use disclosure, performance claims verified | AI disclosure, README with measured numbers | **G4** no pyproject (not installable), no API docs, README links a removed file, claims not checked by CI |
| Ten simple rules (robust / reproducible research software) | version everything, record provenance, automate, test, make results re-runnable | PROV records per run, gates, decision records | **G5** public numbers not yet reproducible by a script from public files (0060 C5) |
| Logging | one format, every job, machine-readable, plus a human summary | activity log (human); per-worker logs; PROV JSON | **G6** scattered script logs; adopt JSON-lines job log beside the activity log |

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
