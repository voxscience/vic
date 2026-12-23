"""Operations state in SQLite: job leases, heartbeats, incidents, health snapshots, controls, star quarantine."""
import json, os, re, time, traceback
from ..db import connect, now

# ---------- incidents, health, controls ----------
def incident(c, probe, severity, action, result="", detail=""):
    c.execute("INSERT INTO incidents(utc, probe, severity, action, result, detail) VALUES(?,?,?,?,?,?)",
              (now(), probe, severity, action, str(result)[:500], str(detail)[:2000]))

def health(c, probe, ok, value=None, detail=""):
    c.execute("INSERT INTO health(utc, probe, ok, value, detail) VALUES(?,?,?,?,?)",
              (now(), probe, None if ok is None else int(bool(ok)), value, str(detail)[:500]))

def prune(c, days=14):
    cut = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - days * 86400))
    c.execute("DELETE FROM health WHERE utc < ?", (cut,))
    c.execute("DELETE FROM star_errors WHERE utc < ?", (time.time() - days * 86400,))

def get(c, key, default=None):
    r = c.execute("SELECT value FROM controls WHERE key=?", (key,)).fetchone()
    return json.loads(r[0]) if r else default

def put(c, key, value):
    c.execute("INSERT INTO controls(key, value, utc) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, "
              "utc=excluded.utc", (key, json.dumps(value), now()))

# ---------- jobs ----------
ACTIVE = ("queued", "leased")

def enqueue(c, kind, note=None):
    """Queue one job of this kind unless one is already queued or running. Returns its id or None."""
    c.execute("BEGIN IMMEDIATE")
    try:
        if c.execute("SELECT 1 FROM jobs WHERE kind=? AND state IN ('queued','leased')", (kind,)).fetchone():
            c.execute("COMMIT"); return None
        i = c.execute("INSERT INTO jobs(kind, state, created, note) VALUES(?, 'queued', ?, ?)", (kind, time.time(), note)).lastrowid
        c.execute("COMMIT"); return i
    except Exception:
        c.execute("ROLLBACK"); raise

def lease(c, job_id, owner, seconds):
    """Take a queued job, or one whose lease has expired. Atomic: exactly one caller gets it."""
    t = time.time()
    return c.execute("UPDATE jobs SET state='leased', lease_owner=?, lease_expires=?, heartbeat=?, started=?, attempts=attempts+1 "
                     "WHERE id=? AND (state='queued' OR (state='leased' AND lease_expires < ?))",
                     (owner, t + seconds, t, t, job_id, t)).rowcount == 1

def finish(c, job_id, ok, exit_code=None, note=None, stopped=False):
    """stopped: the supervisor asked the worker to stop (restart, pause, new targets). Not a failure, so the scoreboard and the
    incident counts see only real failures (v4: hunt runs at every restart were counted as failed)."""
    c.execute("UPDATE jobs SET state=?, ended=?, exit_code=?, note=coalesce(?, note), lease_owner=NULL, lease_expires=NULL WHERE id=?",
              ("done" if ok else ("stopped" if stopped else "failed"), time.time(), exit_code, note, job_id))

def release_expired(c, owner=None):
    """Leases left by a dead supervisor: close them so the work can be scheduled again."""
    return c.execute("UPDATE jobs SET state='interrupted', ended=?, note='lease expired', lease_owner=NULL WHERE state='leased' "
                     "AND (lease_expires < ? OR (? IS NOT NULL AND lease_owner IS NOT ?))",
                     (time.time(), time.time(), owner, owner)).rowcount

def close_dead_runs(c, pid=None, stopped=False):
    """Run-registry rows whose process has ended without closing them become 'aborted'. Live processes are left alone."""
    from .platform import pid_alive
    n = 0
    for run_id, p in c.execute("SELECT run_id, pid FROM runs WHERE ended_utc IS NULL AND (? IS NULL OR pid=?)", (pid, pid)).fetchall():
        if pid is None and pid_alive(p): continue
        c.execute("UPDATE runs SET status=?, ended_utc=?, error=? WHERE run_id=? AND ended_utc IS NULL",
                  ("stopped" if stopped else "aborted", now(), "stopped on request" if stopped else
                   f"process {p} ended without closing its run; the end time is when this was found", run_id)); n += 1
    return n

class Heart:
    """Progress heartbeat of the current worker. Call beat() only when real work has moved forward, so that a process
    that is alive but stuck is seen as stuck. A no-op outside the supervisor (no VIC_JOB)."""
    def __init__(self, c=None):
        self.job = os.environ.get("VIC_JOB"); self.lease_s = float(os.environ.get("VIC_LEASE_S", 900))
        self.c, self.last = c, 0.0
    def beat(self, progress=None, force=False):
        t = time.time()
        if not self.job or (not force and t - self.last < 5): return
        if self.c is None: self.c = connect()
        self.c.execute("UPDATE jobs SET heartbeat=?, lease_expires=?, progress=coalesce(?, progress) WHERE id=?",
                       (t, t + self.lease_s, progress, int(self.job)))
        self.last = t

# ---------- error classes and star quarantine ----------
class NetworkError(RuntimeError):
    """A download failed for a reason other than 'file does not exist'."""

def is_gpu_error(e):
    mod = type(e).__module__ or ""
    return mod.startswith(("cupy", "cupy_backends")) or "CUDA" in str(e).upper() or type(e).__name__ == "OutOfMemoryError"

def is_network_error(e):
    import requests
    return isinstance(e, (NetworkError, requests.RequestException, ConnectionError, TimeoutError))

def is_database_error(e):
    import sqlite3
    return isinstance(e, sqlite3.Error)

def error_class(e):
    """Exception type + the Vic function it came from + message without numbers: one class per cause."""
    where = ""
    for f in traceback.extract_tb(e.__traceback__):
        if "vic" in f.filename.replace("\\", "/"): where = f.name
    msg = re.sub(r"[-+]?\d[\d.e+-]*", "#", str(e))[:80]
    return f"{type(e).__name__}@{where or '?'}: {msg}"

QUARANTINE_AFTER = 2
NETWORK_QUARANTINE_AFTER = 8     # spread over breaker backoffs: only a file that never downloads gets here

def star_error(c, tic, e):
    """Record a star's failure and decide what happens to it: 'QUEUED' (retry) or 'QUARANTINED'."""
    ec = error_class(e); t = now()
    c.execute("INSERT INTO star_errors(utc, tic, error_class) VALUES(?,?,?)", (time.time(), tic, ec))
    c.execute("INSERT INTO quarantine(tic, error_class, count, first_utc, last_utc, message) VALUES(?,?,1,?,?,?) "
              "ON CONFLICT(tic, error_class) DO UPDATE SET count=count+1, last_utc=excluded.last_utc, message=excluded.message",
              (tic, ec, t, t, str(e)[:500]))
    n = c.execute("SELECT count FROM quarantine WHERE tic=? AND error_class=?", (tic, ec)).fetchone()[0]
    bad = n >= (NETWORK_QUARANTINE_AFTER if is_network_error(e) else QUARANTINE_AFTER)
    status = "QUARANTINED" if bad else "QUEUED"
    c.execute("UPDATE targets SET status=?, tries=tries+1, updated=? WHERE tic=?", (status, time.time(), tic))
    if bad:
        c.execute("UPDATE quarantine SET state='quarantined' WHERE tic=? AND error_class=?", (tic, ec))
        incident(c, "star-errors", "info", "quarantine", f"TIC {tic} after {n} x {ec}", str(e))
    return status

def star_ok(c, tic):
    c.execute("DELETE FROM quarantine WHERE tic=? AND state='watch'", (tic,))

def requeue_stale_claims(c, older_than_s):
    return c.execute("UPDATE targets SET status='QUEUED' WHERE status='CLAIMED' AND coalesce(updated, 0) < ?",
                     (time.time() - older_than_s,)).rowcount
