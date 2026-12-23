# 0003 Version 2 infrastructure and the truth meter

Date: 2026-12-14.

Changes:

- Settings moved to config/vic.toml; a settings hash is stored with every run.
- Run registry (`runs` table), JSON-lines event logs (state/logs), W3C PROV document per run (state/prov).
- Code-version guard: runs refuse to start with uncommitted code changes (VIC_DEV=1 marks a
  development run, excluded from results).
- Numbered database migrations (schema_migrations); all inserts name their columns. The v1 database was
  backed up first: state/backup/vic_v1.0.0_20261214.db (SHA-256 recorded alongside).
- Camera and CCD per star and sector recorded (for the instrument-glitch veto).
- Truth meter: for a fixed 3% of stars each, the hunt also searches an injected-planet copy (batman model,
  Rp 0.7-4 Earth radii, P 1-100 d, log-uniform), an inverted copy and a sector-scrambled copy, with the
  identical pipeline. Results go to the `injections` and `falsealarms` tables.
- Regression gate (tools/gate.py): unit tests, the 168-TOI review test (minimum 140), and a 100-star truth set
  compared with a stored baseline.

Acceptance: the first gate run sets the baseline for the v1 detector; its report is in docs/gate/.
Expected cost: about 9% more GPU searches (3 extra copies for 3% of stars each).
