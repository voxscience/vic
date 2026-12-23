"""Operations platform: leases, quarantine, breakers, prefetch, backups, releases, and a real supervisor with fake workers."""
import os, shutil, sqlite3, subprocess, sys, textwrap, threading, time
import pytest
from vic import db, fetch
from vic.ops import backup, gates, releases, store
pytestmark = pytest.mark.skipif(os.name == "nt", reason="the supervisor runs on Linux")

@pytest.fixture
def base(tmp_path, monkeypatch):
    """A private data folder; every module that bound the database path is pointed at it."""
    monkeypatch.setattr(db, "DB", tmp_path / "vic.db"); monkeypatch.setattr(db, "_migrated", False)
    return db.connect()

# ---------- store ----------
def test_one_lease_per_job_and_expiry(base):
    j = store.enqueue(base, "hunt"); assert store.enqueue(base, "hunt") is None
    assert store.lease(base, j, "a", 100) and not store.lease(base, j, "b", 100)
    base.execute("UPDATE jobs SET lease_expires=0"); assert store.lease(base, j, "b", 100)
    assert store.release_expired(base, "c") == 1 and base.execute("SELECT state FROM jobs").fetchone()[0] == "interrupted"

def test_requested_stop_is_not_a_failure(base):
    a, b = store.enqueue(base, "hunt"), store.enqueue(base, "deep")
    store.finish(base, a, False, -15, "restart", stopped=True); store.finish(base, b, False, 1)
    assert dict(base.execute("SELECT kind, state FROM jobs")) == dict(hunt="stopped", deep="failed")

def test_star_quarantined_after_two_same_class_errors(base):
    for t in (1, 2): base.execute("INSERT INTO targets(tic, status) VALUES(?, 'CLAIMED')", (t,))
    def fail(i):
        try: raise ValueError(f"bad value {i}")
        except ValueError as e: return e
    assert store.star_error(base, 1, fail(1)) == "QUEUED" and store.star_error(base, 1, fail(2)) == "QUARANTINED"
    assert [store.star_error(base, 2, store.NetworkError("HTTP 503")) for _ in range(8)][-2:] == ["QUEUED", "QUARANTINED"]
    assert base.execute("SELECT COUNT(*) FROM incidents WHERE action='quarantine'").fetchone()[0] == 2

def test_dead_runs_become_aborted(base):
    p = subprocess.Popen(["true"]); p.wait()
    base.execute("INSERT INTO runs(run_id, pid) VALUES('dead', ?), ('me', ?)", (p.pid, os.getpid()))
    assert store.close_dead_runs(base) == 1 and dict(base.execute("SELECT run_id, status FROM runs").fetchall()) == dict(dead="aborted", me=None)

def test_run_status(base, monkeypatch, tmp_path):
    from vic import provenance as pv
    monkeypatch.setenv("VIC_DEV", "1"); monkeypatch.setattr(pv, "LOGS", tmp_path / "l"); monkeypatch.setattr(pv, "PROV", tmp_path / "p")
    with pv.Run("t1"): pass
    with pytest.raises(SystemExit):
        with pv.Run("t2"): raise SystemExit(75)
    assert dict(base.execute("SELECT kind, status FROM runs").fetchall()) == dict(t1="ok", t2="error")

# ---------- gates ----------
def test_breaker_opens_backs_off_and_closes(base):
    t = 1000.0; assert [gates.breaker_step(base, "mast", False, t)[0] for _ in range(3)] == ["closed", "closed", "open"]
    assert not gates.breaker_due(base, "mast", t + 59) and gates.breaker_due(base, "mast", t + 60)
    for _ in range(10): gates.breaker_step(base, "mast", False, t)
    assert gates.breaker(base, "mast")["until"] == t + 1800 and gates.breaker_step(base, "mast", True, t) == ("closed", True)

def test_prefetch_shrinks_but_never_stalls():
    mem = [1.0]; g = gates.Prefetch(24, log=lambda *a: None, mem=lambda: mem[0], floor=lambda: 2.0, disk=lambda: 1e15)
    for _ in range(9): g.adjust()
    stop = threading.Event(); assert g.limit == 2 and g.acquire(stop) and g.acquire(stop)
    mem[0] = 10.0
    for _ in range(40): g.adjust()
    assert g.limit == 24

def test_outage_is_not_mistaken_for_missing_data(monkeypatch):
    class R:
        status_code = 503; content = b""
    monkeypatch.setattr(fetch.time, "sleep", lambda s: None); monkeypatch.setattr(fetch, "_session", type("S", (), dict(get=staticmethod(lambda *a, **k: R()))))
    with pytest.raises(store.NetworkError): fetch._get("mast:x", strict=True)
    R.status_code = 404; assert fetch._get("mast:x", strict=True) is None
    from vic import sectors, targets
    R.status_code = 503
    monkeypatch.setattr(sectors.requests, "get", lambda *a, **k: R()); monkeypatch.setattr(sectors.time, "sleep", lambda s: None)
    for f in (sectors.sector_constants, targets.target_lists):
        with pytest.raises(store.NetworkError): f()

# ---------- backups ----------
def test_backup_restore_of_a_corrupt_database(base, tmp_path, monkeypatch):
    D = tmp_path / "vic.db"; monkeypatch.setattr(backup, "STATE", tmp_path)
    for i in range(3000): base.execute("INSERT INTO targets(tic, status) VALUES(?, 'DONE')", (i,))
    for k in range(9): (tmp_path / "b").mkdir(exist_ok=True); (tmp_path / "b" / f"{backup.PREFIX}2020010{k}T000000Z.db").write_bytes(b"old")
    out = backup.make(tmp_path / "b", keep=7, db=D); assert len(list((tmp_path / "b").glob("*.db"))) == 7
    base.execute("PRAGMA wal_checkpoint(TRUNCATE)"); base.close()
    with open(D, "r+b") as fh: fh.seek(8192); fh.write(os.urandom(20000))
    assert backup.check(D)[0] is False
    (tmp_path / "b" / f"{backup.PREFIX}20990101T000000Z.db").write_bytes(b"damaged backup")
    assert backup.restore(tmp_path / "b", db=D) == out and backup.check(D, full=True)[0]
    assert sqlite3.connect(D).execute("SELECT COUNT(*) FROM targets").fetchone()[0] == 3000 and list(tmp_path.glob("vic.db.corrupt-*"))

# ---------- releases ----------
def test_rollback_picks_the_last_gated_release(tmp_path, monkeypatch):
    for k, v in dict(REL=tmp_path / "r", CUR=tmp_path / "current", HIST=tmp_path / "r" / "h.jsonl", HOME=tmp_path).items(): monkeypatch.setattr(releases, k, v)
    for s in "abc": (tmp_path / "r" / s).mkdir(parents=True)
    monkeypatch.setattr(releases, "gated", lambda p: p.name != "b")
    for s in "abc": releases.switch(s, "deploy")
    assert releases.current() == "c" and releases.previous_gated() == "a" and releases.previous_gated(["a"]) is None
    assert releases.history()[-1]["was"] == "b"

# ---------- the supervisor itself ----------
WORKER = """
import os, signal, sys, time; sys.path.insert(0, {code!r})
from vic import db; db.DB = {db!r}; db._migrated = True
from vic.ops import store
mode = sys.argv[1]; h = store.Heart(); h.beat("up", force=True)
if mode == "crash": sys.exit(1)
if mode == "gpu": sys.exit(75)
if mode == "deaf": signal.signal(signal.SIGTERM, signal.SIG_IGN)
while True: time.sleep(0.1); mode == "good" and h.beat("fine", force=True)
"""
@pytest.fixture
def sup(base, tmp_path, monkeypatch):
    from vic.ops import supervisor as S
    from vic.config import CODE
    w = tmp_path / "w.py"; w.write_text(textwrap.dedent(WORKER).format(code=str(CODE), db=str(tmp_path / "vic.db")))
    monkeypatch.setattr(S, "STATE", tmp_path); monkeypatch.setenv("VIC_DEV", "1")
    monkeypatch.setattr(S.probes, "gpu", lambda: (True, 1.0, "ok")); monkeypatch.setattr(S.probes, "integrity", lambda: (True, 0.1, "ok"))
    made = []
    def make(mode, **cfg):
        c = {k: dict(v) for k, v in S.OPS.items()}; c["supervisor"].update(stop_grace_s=1, probe_s=1e9); c["workers"] = dict(hunt=True); c["heartbeat"]["hunt"] = cfg.pop("limit", 60)
        s = S.Supervisor(cmds=dict(hunt=[sys.executable, str(w), mode]), cfg=c); s.startup(); s.last_probe = s.last_int = time.time(); made.append(s); return s
    yield make
    for s in made: s.stop_all("test over")

def spin(s, until, t=30):
    end = time.time() + t
    while time.time() < end:
        s.tick()
        if until(): return
        time.sleep(0.05)
    pytest.fail("condition not reached")
def actions(s): return [r[0] for r in s.c.execute("SELECT action FROM incidents").fetchall()]

def test_supervisor_restarts_a_killed_worker(sup):
    s = sup("good"); w = s.w["hunt"]; spin(s, lambda: w.alive); first = w.proc.pid; os.kill(first, 9)
    spin(s, lambda: w.proc is None); w.next_start = 0; spin(s, lambda: w.alive)
    assert w.proc.pid != first and any("crashed" in a for a in actions(s))
    s.stop_all("end"); assert not w.alive and s.c.execute("SELECT COUNT(*) FROM jobs WHERE state='leased'").fetchone()[0] == 0

def test_supervisor_kills_a_stuck_worker_that_ignores_sigterm(sup):
    s = sup("deaf", limit=3); w = s.w["hunt"]; spin(s, lambda: w.alive); first = w.proc.pid
    spin(s, lambda: w.alive and w.proc.pid != first); assert any("no progress" in a for a in actions(s))

def test_open_breaker_protects_a_waiting_worker(sup):
    s = sup("stuck", limit=2); w = s.w["hunt"]; store.put(s.c, "breaker:mast", dict(state="open", fails=3, until=time.time() + 99)); spin(s, lambda: w.alive); pid = w.proc.pid
    end = time.time() + 5
    while time.time() < end: s.tick(); time.sleep(0.05)
    assert w.alive and w.proc.pid == pid

def test_outage_holds_back_new_jobs_but_not_running_ones(sup):
    s = sup("good"); s.cfg["workers"]["review"] = True; store.put(s.c, "breaker:exofop", dict(state="open", fails=3, until=time.time() + 99))
    assert s.blocked("review") == "exofop unreachable" and s.blocked("review", running=True) is None and s.blocked("hunt") is None

def test_gpu_fault_pauses_then_resumes(sup, monkeypatch):
    from vic.ops import supervisor as S
    monkeypatch.setattr(S.probes, "gpu", lambda: (False, None, "CUDA_ERROR_UNKNOWN")); s = sup("gpu"); spin(s, lambda: "hunt" in s.paused)
    s.cmds["hunt"][-1] = "good"; w = s.w["hunt"]; w.next_start = 0
    for _ in range(20): s.tick(); time.sleep(0.02)
    assert not w.alive; s.gpu_result((True, 1, "ok")); spin(s, lambda: w.alive); assert not w.crashes

def test_gpu_exit_with_a_healthy_gpu_counts_as_a_crash(sup):
    s = sup("gpu"); w = s.w["hunt"]; spin(s, lambda: len(w.crashes) == 1)

def test_worker_exit_codes():
    from vic.config import CODE
    for err, code in (("sqlite3.DatabaseError('malformed')", 76), ("RuntimeError('CUDA_ERROR_LAUNCH_FAILED')", 75), ("ValueError('x')", 1), ("SystemExit(0)", 0)):
        src = f"import sqlite3\nfrom vic.ops.stop import run_worker\ndef f(): raise {err}\nrun_worker(f)"
        assert subprocess.run([sys.executable, "-c", src], cwd=CODE, capture_output=True).returncode == code

def test_crash_loop_rolls_back_once(sup, monkeypatch):
    from vic.ops import supervisor as S
    s = sup("crash"); w = s.w["hunt"]; got = []
    monkeypatch.setattr(S.releases, "current", lambda: S.CODE.name); monkeypatch.setattr(S.releases, "previous_gated", lambda bad: "older" if S.CODE.name in bad else None)
    monkeypatch.setattr(S.releases, "switch", lambda sha, why: got.append(sha))
    def go(): w.next_start = 0; return s.exit is not None
    spin(s, go); assert got == ["older"] and s.exit == 3 and len(w.crashes) == 3

def test_crash_loop_without_fallback_holds_the_worker(sup):
    s = sup("crash"); w = s.w["hunt"]
    def go():
        if w.next_start < time.time() + 1000: w.next_start = 0; return False
        return True
    spin(s, go); assert len(w.crashes) == 3 and any("held for 30 min" in a for a in actions(s))

def test_supervisor_restores_a_damaged_database(sup, tmp_path, monkeypatch):
    from vic.ops import supervisor as S
    monkeypatch.setattr(backup, "STATE", tmp_path); s = sup("good"); w = s.w["hunt"]; spin(s, lambda: w.alive)
    backup.make(tmp_path / "b", db=tmp_path / "vic.db"); s.c.execute("INSERT INTO targets(tic) VALUES(1)")     # the backup holds a live lease
    monkeypatch.setattr(S.probes, "integrity", lambda: (False, 1, "malformed")); monkeypatch.setattr(S.backup, "restore", lambda: real(tmp_path / "b", db=tmp_path / "vic.db"));
    s.integrity_result((False, 1, "malformed")); assert not w.alive
    assert any("restored" in a for a in actions(s)) and s.c.execute("SELECT COUNT(*) FROM targets").fetchone()[0] == 0
    spin(s, lambda: w.alive)                                 # and the hunt runs again
real = backup.restore

def test_status_page_escapes_and_reports(base, monkeypatch):
    from vic.ops import web
    store.health(base, "gpu", True, 1.0, "<b>x</b>"); store.incident(base, "a", "critical", "<script>")
    s = web.status(base); h = web.page(s); assert "<script>" not in h and "&lt;script&gt;" in h and "Hunt not running" in h
