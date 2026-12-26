"""SQLite access with numbered, recorded migrations (council report, audit control 4).

Each migration runs once, in order, inside a transaction, and is recorded in schema_migrations with its UTC
time. Code never relies on column order: every INSERT names its columns."""
import sqlite3, time
from .config import DB

def _script(c, sql):
    """Run a multi-statement script inside the CURRENT transaction (sqlite3.executescript would commit first)."""
    for stmt in sql.split(";"):
        if stmt.strip():
            c.execute(stmt)

def _add_col(c, table, col, decl):
    cols = [r[1] for r in c.execute(f"PRAGMA table_info({table})")]
    if col not in cols:
        c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")

def m0001_baseline(c):
    """v1 schema as it stood at tag v1.0.0 (columns added ad hoc in v1 are made explicit here)."""
    _script(c, """
    CREATE TABLE IF NOT EXISTS targets(
      tic INTEGER PRIMARY KEY, priority REAL, nsec INTEGER, tmag REAL, teff REAL, rad REAL,
      known_toi TEXT, status TEXT DEFAULT 'QUEUED', tries INTEGER DEFAULT 0, updated REAL);
    CREATE INDEX IF NOT EXISTS t_pri ON targets(status, priority DESC);
    CREATE TABLE IF NOT EXISTS results(
      tic INTEGER PRIMARY KEY, nsec INTEGER, npts INTEGER, baseline_d REAL, cdpp_ppm REAL,
      nsignals INTEGER, seconds REAL, utc TEXT, note TEXT);
    CREATE TABLE IF NOT EXISTS signals(
      id INTEGER PRIMARY KEY AUTOINCREMENT, tic INTEGER, rank INTEGER, kind TEXT,
      period REAL, t0 REAL, dur_h REAL, depth_ppm REAL, snr REAL, sde REAL, ntr INTEGER,
      rp_re REAL, odd_even_sig REAL, secondary_sig REAL, max_single_frac REAL,
      centroid_sig REAL, dur_ratio REAL, known TEXT, verdict TEXT, flags TEXT, plot TEXT, utc TEXT);
    CREATE INDEX IF NOT EXISTS s_v ON signals(verdict);
    CREATE INDEX IF NOT EXISTS s_tic ON signals(tic);
    CREATE TABLE IF NOT EXISTS reviews(signal_id INTEGER PRIMARY KEY, tic INTEGER, status TEXT, score REAL,
      reasons TEXT, fit TEXT, package TEXT, utc TEXT);
    """)
    for col, decl in (("ra", "REAL"), ("dec", "REAL"), ("sectors", "TEXT"), ("nsec_total", "INTEGER")):
        _add_col(c, "targets", col, decl)
    _add_col(c, "reviews", "deep", "TEXT")

def m0002_runs(c):
    """Run registry and run attribution of results."""
    _script(c, """
    CREATE TABLE IF NOT EXISTS runs(run_id TEXT PRIMARY KEY, kind TEXT, started_utc TEXT, ended_utc TEXT,
      status TEXT, version TEXT, commit_sha TEXT, branch TEXT, dirty INTEGER, dev INTEGER, settings_hash TEXT,
      counts TEXT, error TEXT, note TEXT, pid INTEGER);
    """)
    for t in ("results", "signals", "reviews"):
        _add_col(c, t, "run_id", "TEXT")

def m0003_truth_meter(c):
    """Injection-recovery and false-alarm measurement (council improvements 1 and 2)."""
    _script(c, """
    CREATE TABLE IF NOT EXISTS injections(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, tic INTEGER,
      period REAL, t0 REAL, rp_re REAL, rp_rs REAL, b REAL, a_rs REAL, u1 REAL, u2 REAL, depth_ppm REAL,
      dur_h REAL, n_in_data INTEGER, tmag REAL, teff REAL, rad REAL, cdpp_ppm REAL,
      recovered INTEGER, recovered_as TEXT, rec_period REAL, rec_snr REAL, rec_sde REAL, rec_verdict TEXT,
      rec_flags TEXT, utc TEXT);
    CREATE TABLE IF NOT EXISTS falsealarms(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, tic INTEGER,
      method TEXT, rank INTEGER, kind TEXT, period REAL, t0 REAL, dur_h REAL, depth_ppm REAL, snr REAL,
      sde REAL, ntr INTEGER, verdict TEXT, flags TEXT, utc TEXT);
    CREATE TABLE IF NOT EXISTS truth_stars(tic INTEGER, run_id TEXT, method TEXT, utc TEXT,
      PRIMARY KEY(tic, method));
    CREATE TABLE IF NOT EXISTS star_sectors(tic INTEGER, sector INTEGER, camera INTEGER, ccd INTEGER,
      PRIMARY KEY(tic, sector));
    """)

def m0004_peaks(c):
    """Strongest first-pass periodogram peak per truth copy, recorded even below the search thresholds, so that
    lower thresholds can be evaluated (decision 0004)."""
    for col, decl in (("peak_period", "REAL"), ("peak_snr", "REAL"), ("peak_sde", "REAL"), ("peak_match", "INTEGER")):
        _add_col(c, "injections", col, decl)
    _script(c, """
    CREATE TABLE IF NOT EXISTS nullpeaks(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, tic INTEGER, method TEXT,
      peak_period REAL, peak_snr REAL, peak_sde REAL, baseline_d REAL, nsectors INTEGER, utc TEXT)
    """)

def m0005_ops_and_tces(c):
    """v3: operations tables, threshold-crossing events (TCEs) with all metrics, per-copy truth ledger, LEO shadow metrics."""
    _script(c, """
    CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'queued',
      lease_owner TEXT, lease_expires REAL, heartbeat REAL, progress TEXT, attempts INTEGER NOT NULL DEFAULT 0,
      pid INTEGER, created REAL, started REAL, ended REAL, exit_code INTEGER, note TEXT);
    CREATE INDEX IF NOT EXISTS j_ks ON jobs(kind, state);
    CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY AUTOINCREMENT, utc TEXT, probe TEXT, severity TEXT,
      action TEXT, result TEXT, detail TEXT);
    CREATE INDEX IF NOT EXISTS i_utc ON incidents(utc);
    CREATE TABLE IF NOT EXISTS health(id INTEGER PRIMARY KEY AUTOINCREMENT, utc TEXT, probe TEXT, ok INTEGER, value REAL, detail TEXT);
    CREATE INDEX IF NOT EXISTS h_pu ON health(probe, id);
    CREATE TABLE IF NOT EXISTS quarantine(tic INTEGER, error_class TEXT, count INTEGER, first_utc TEXT, last_utc TEXT,
      message TEXT, state TEXT DEFAULT 'watch', PRIMARY KEY(tic, error_class));
    CREATE TABLE IF NOT EXISTS star_errors(id INTEGER PRIMARY KEY AUTOINCREMENT, utc REAL, tic INTEGER, error_class TEXT);
    CREATE INDEX IF NOT EXISTS se_utc ON star_errors(utc);
    CREATE TABLE IF NOT EXISTS controls(key TEXT PRIMARY KEY, value TEXT, utc TEXT);
    CREATE TABLE IF NOT EXISTS tces(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, tic INTEGER, source TEXT, k INTEGER,
      signal_id INTEGER, injection_id INTEGER, rank INTEGER, period REAL, t0 REAL, dur_h REAL, depth_ppm REAL, snr REAL,
      sde REAL, ntr INTEGER, rp_re REAL, odd_even_sig REAL, odd_even_diff REAL, secondary_sig REAL, secondary_ppm REAL,
      max_single_frac REAL, min_half_snr REAL, centroid_sig REAL, var_z REAL, var_amp_ppm REAL, dur_ratio REAL,
      known TEXT, verdict TEXT, flags TEXT, is_injection INTEGER, utc TEXT);
    CREATE INDEX IF NOT EXISTS tc_src ON tces(source, verdict);
    CREATE INDEX IF NOT EXISTS tc_tic ON tces(tic);
    CREATE TABLE IF NOT EXISTS leo_metrics(tce_id INTEGER PRIMARY KEY, fa INTEGER, fp INTEGER, reasons TEXT, metrics TEXT,
      error TEXT, seconds REAL, version TEXT, utc TEXT);
    CREATE TABLE IF NOT EXISTS truth_copies(tic INTEGER, method TEXT, k INTEGER, run_id TEXT, n_tce INTEGER,
      n_candidate INTEGER, max_snr REAL, peak_snr REAL, peak_sde REAL, baseline_d REAL, nsectors INTEGER, utc TEXT,
      PRIMARY KEY(tic, method, k));
    """)
    for col, decl in (("dist", "TEXT"), ("k", "INTEGER"), ("exp_snr", "REAL"), ("n_transits", "INTEGER"), ("outcome", "TEXT"),
                      ("match_class", "TEXT"), ("phase_drift", "REAL"), ("epoch_off_d", "REAL"), ("span_d", "REAL")):
        _add_col(c, "injections", col, decl)

def m0006_phase1_phase2(c):
    """Red-noise SNR per TCE (decision 0013) and the shadow difference-image results for FFI-only signals (decision 0016)."""
    _add_col(c, "tces", "snr_pink", "REAL")
    c.execute("""CREATE TABLE IF NOT EXISTS ffi_diff(id INTEGER PRIMARY KEY AUTOINCREMENT, signal_id INTEGER, tic INTEGER, source TEXT,
      verdict TEXT, offset_arcsec REAL, quality REAL, sector INTEGER, n_sectors INTEGER, halo_ratio REAL, aperture_sig REAL,
      spoc_offset_arcsec REAL, detail TEXT, seconds REAL, utc TEXT, run_id TEXT)""")
    c.execute("CREATE INDEX IF NOT EXISTS fd_sig ON ffi_diff(signal_id)")

def m0007_star_props(c):
    """Catalogue values that define the searchable-dwarf sample (decision 0014)."""
    c.execute("""CREATE TABLE IF NOT EXISTS star_props(tic INTEGER PRIMARY KEY, gaia INTEGER, gmag REAL, plx_snr REAL, logg REAL, contratio REAL,
      teff REAL, ruwe REAL, utc TEXT, ruwe_utc TEXT)""")
    c.execute("CREATE INDEX IF NOT EXISTS sp_gaia ON star_props(gaia)")

def m0008_scores(c):
    """Outside and own scores of signals, shadow only (decisions 0025-0027)."""
    c.execute("CREATE TABLE IF NOT EXISTS scores(signal_id INTEGER, tic INTEGER, model TEXT, score REAL, label TEXT, detail TEXT, utc TEXT, PRIMARY KEY(signal_id, model))")

def m0009_keep_reviewed_signals(c):
    """Trust tests B3/B4: a reviewed signal is the source of the numbers its package prints. A manual clean-up on 2026-12-21
    deleted reviewed signal rows and left 37 reviews (2 packages) without their source. The database now refuses it."""
    c.execute("""CREATE TRIGGER IF NOT EXISTS keep_reviewed_signals BEFORE DELETE ON signals
                 WHEN EXISTS (SELECT 1 FROM reviews WHERE signal_id = OLD.id)
                 BEGIN SELECT RAISE(ABORT, 'signal has a review; delete the review first (B4)'); END""")

def m0010_supersede(c):
    """Decision 0109: a star's newest search supersedes its earlier signals and their reviews (history kept, never deleted)."""
    for t, col, typ in (("signals", "superseded_run", "INTEGER"), ("signals", "superseded_verdict", "TEXT"), ("reviews", "superseded_status", "TEXT")):
        if col not in [x[1] for x in c.execute(f"PRAGMA table_info({t})").fetchall()]:
            c.execute(f"ALTER TABLE {t} ADD COLUMN {col} {typ}")

def supersede(c, tic, keep_ids, run_id):
    """Decision 0109: inside the transaction that writes a search of `tic`, supersede every earlier signal row of the star that
    this search did not reproduce (keep_ids = rows written or reused by decision 0047), and the reviews of those rows.
    Returns (signals superseded, reviews superseded)."""
    keep = sorted({int(i) for i in keep_ids})
    notin = f" AND id NOT IN ({','.join('?' * len(keep))})" if keep else ""    # NOT IN (NULL) would match nothing
    old = [r[0] for r in c.execute(f"SELECT id FROM signals WHERE tic=? AND verdict IS NOT 'SUPERSEDED'{notin}", [tic] + keep)]
    if not old: return 0, 0
    q = ",".join("?" * len(old))
    c.execute(f"UPDATE signals SET superseded_run=?, superseded_verdict=verdict, verdict='SUPERSEDED' WHERE id IN ({q})", [run_id] + old)
    nr = c.execute(f"UPDATE reviews SET superseded_status=status, status='SUPERSEDED' WHERE signal_id IN ({q}) AND status IS NOT 'SUPERSEDED'", old).rowcount
    return len(old), nr

MIGRATIONS = [m0001_baseline, m0002_runs, m0003_truth_meter, m0004_peaks, m0005_ops_and_tces, m0006_phase1_phase2, m0007_star_props, m0008_scores,
              m0009_keep_reviewed_signals, m0010_supersede]

def migrate(c):
    c.execute("CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY, name TEXT, applied_utc TEXT)")
    done = {r[0] for r in c.execute("SELECT version FROM schema_migrations")}
    for i, m in enumerate(MIGRATIONS, start=1):
        if i in done: continue
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT 1 FROM schema_migrations WHERE version=?", (i,)).fetchone():   # another process won the race
            c.execute("ROLLBACK"); continue
        try:
            m(c)
            c.execute("INSERT INTO schema_migrations VALUES(?,?,?)", (i, m.__name__, now()))
            c.execute("COMMIT")
        except Exception:
            c.execute("ROLLBACK"); raise

_migrated = False
def connect(path=None):
    """The production database, or a scratch one with the same schema (gate)."""
    global _migrated
    c = sqlite3.connect(path or DB, timeout=120, isolation_level=None)
    c.execute("PRAGMA journal_mode=WAL")
    if path: migrate(c)
    elif not _migrated:
        migrate(c); _migrated = True
    return c

def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
