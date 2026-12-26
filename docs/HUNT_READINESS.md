# Hunt readiness checklist (v5)

Purpose: the steps between "trust standard 16/16" and the first live hunt batch, so resumption is a checked procedure, not an
improvisation.
Status column: checked = verified on the date given; open = still to do.

## 1. Entry condition
| # | Item | How it is checked | Status |
|---|---|---|---|
| 1.1 | Trust standard 16 of 16 PASS, each with its evidence | `ops/trust/trust_status.py` summary; state/trust_status.json | open (5 of 16 at 2026-12-24 21:00 UTC) |
| 1.2 | Every adopted change is in one gated release candidate (v5.2): 0097b, 0100, 0104 if their marks pass; 0101, 0103 | trial gate + regression gate reports in docs/gate/ | open |
| 1.3 | D1 graded on exactly that switch set (L51) | run record names commit + switches | open (running on 70ed639 + 0097b, 0100, 0104) |

## 2. Live system health (read-only checks)
| # | Item | How it is checked | Status |
|---|---|---|---|
| 2.1 | Live database integrity | `sqlite3 file:...vic.db?mode=ro "pragma quick_check"` | checked 2026-12-24: ok |
| 2.2 | Disk space | `df -h /var/lib/vic` | checked 2026-12-24: 461 GB free (52% used) |
| 2.3 | Recent database backup | newest vic-v3-*.db on the backup disk | checked 2026-12-24: 02:57 UTC same day |
| 2.4 | Outbox backups before every live write | backup/outbox-before-*.tgz | checked: before B3 and before the duplicate retirement |
| 2.5 | Scheduled jobs run from the release | `crontab -l`: /opt/vic/current/ops/scheduled/run-{hourly,5min}.sh | checked 2026-12-24 |
| 2.6 | Report fields and record correlation on live (B3, B4) | tools/correlate.py on a fresh snapshot | open (after the v5.1 live re-render) |

## 3. First batch after the freeze is lifted
| # | Item | Why | Status |
|---|---|---|---|
| 3.1 | Small batch first (agreed small batches), then normal pace | a release bug once crashed the deep stage on every new lead (45ba016, L-record) | open |
| 3.2 | Watch: activity.log, 5-minute scoreboard, deep stage completes on a new lead, review stage writes fits with rho_max_ratio | each stage exercised once on live data | open |
| 3.3 | External services degrade, never block: Gaia, MAST, ExoFOP failures recorded and retried | standing rule 6 | open (watch in batch 1) |
| 3.4 | Every new candidate gets a vetting sheet (C2-C4 pages) before any public step | trust tests C1-C5 are per candidate | open |

## 4. Rollback
| # | Item | How | Status |
|---|---|---|---|
| 4.1 | Previous release kept | /opt/vic/releases/<sha>; `current` symlink switched back by the deploy script | checked: releases kept |
| 4.2 | Freeze can be restored at once | recreate state/FREEZE (the hunt pauses at the next step) | standing |

## 5. Full review of existing candidates after the freeze (prepared 2026-12-24)
The live database holds candidates found by pre-v5 code: 3,064 stars with a CANDIDATE signal, 572 of them at a review stage
(SHORTLIST 205, OUTBOX 175, CAUTION 165, STRONG 10, UPDATE 7, CHECK_PRIOR 40, INCOMPLETE 63 reviews). Plan:
| # | Step | How | Status |
|---|---|---|---|
| 5.1 | Frozen star list | tools/resweep.py freeze -> ops/calibration/resweep_stars.json (sha256 dde493bfd4913722) | done |
| 5.2 | Dry run, review-stage stars: search only with the release candidate, trial root, compare old status vs new verdict | ~/m3/run_resweep.sh -> ~/m3/resweep/report.txt | armed (starts when the 0104 run ends) |
| 5.3 | Dry run, the other 2,492 CANDIDATE stars | same tool, `all` | after the 16/16 grades (CPU) |
| 5.4 | Supersede rule for re-searched stars: earlier signals/reviews kept for history but marked superseded; counts, scorecards and exports use the newest search only | decision 0109, migration m0010, tests/test_supersede_0109.py; suite 282 passed | in the v5.2 gate |
| 5.6a | Staged full update of the 3,064 candidate stars on the released v5.2 (hunt -> review -> deep on a copy) | ~/m3/run_stage52.sh (starts on the v5.2 deploy) -> ~/m3/stage52/report.md (tools/stage_report.py) | armed |
| 5.6 | Live re-queue: review-stage stars first, then other candidate stars, then the normal queue (617,905 QUEUED), in small batches; B3/B4 correlate after each batch | targets.status = 'QUEUED' for the list (live write, approval at that time) | open |
| 5.7 | Deep-stage capacity: TRICERATOPS 2 local slots (~30 min each under load) + 1-2 on the second machine (~3-19 min) | ~/m3/tri_wrap.sh (B2 execution) | measured on B2 |
