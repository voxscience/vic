# ops/: operational scripts (versioned, tested and gated like the pipeline)

Everything that produces a grade, a measurement, a report or a public file lives here (systems engineering document, gap G1).
Code is located relative to this folder (`$OPS`); outputs stay in the data folders (`/var/lib/vic`, the scoreboard folder).

| Folder | What | Run by |
|---|---|---|
| scheduled/ | 5-minute and hourly rescoring, scoreboard, data-gap summary | cron (`run-5min.sh`, `run-hourly.sh`) |
| measure/ | A2 full-frame difference images, D3 and S5 false-alarm tests, 20-run TRICERATOPS | hourly job; by hand |
| report/ | vetting sheets, GOLD dossier, science value (TSM/ESM, RV K, regimes) | after rescore; by hand |
| publish/ | public export, scrubber (every public file passes it), Zenodo drafts (never publishes) | by hand; blocked by `state/FREEZE` |
| calibration/ | blind calibration (decision 0058), pre-registered sample (sha256 recorded) | by hand |
| trust/ | trust standard status (decision 0060), results with evidence | after each test |
| gate/ | gate-and-deploy runner | by hand |
| actlog | one line per job, change, candidate, grade or error, in /var/lib/vic/activity.log | everything |
| archive/ | one-off scripts that produced past results, kept read-only for traceability | not run |

Tests: tests/test_ops_scripts.py (every script parses; publish guards; scrubber; trust status).
