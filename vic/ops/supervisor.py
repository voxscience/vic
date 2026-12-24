"""Vic supervisor: one process that runs every worker, watches the machine and repairs what it can.

  python -m vic.ops.supervisor          (normally: systemctl start vic)

Each worker is a child process that holds a lease on a row in `jobs` and reports progress there. Every tick the supervisor
reaps and restarts workers and starts due jobs; every 60 s a probe thread checks GPU, network, disk, memory, throughput and
error rates. Every automatic action is rate-limited and written to `incidents`."""
import collections, concurrent.futures as cf, os, shutil, signal, socket, subprocess, sys, time, traceback
from ..config import CODE, STATE
from ..db import connect
from . import backup, gates, probes, releases, store
from .platform import OPS, disk_free, memory, ram_floor
from .stop import EXIT_DB, EXIT_GPU

PY = [sys.executable, "-u", "-W", "ignore"]
CMD = dict(hunt=["-m", "vic.hunt"], truth=["-m", "vic.campaign"], web=["-m", "vic.ops.web"],
           review=["-m", "vic.review", "review"], deep=["-m", "vic.review", "deep"], refresh=["-m", "vic.targets"], backup=["-m", "vic.ops.backup"],
           daily=["-m", "vic.ops.daily"], sector_check=[str(CODE / "tools" / "new_sector_check.py")], feed=["-m", "vic.feeder"])
CONTINUOUS = ("web", "hunt", "truth")
NEEDS_GPU = ("hunt", "truth")
SCIENCE = ("hunt", "truth", "review", "deep")                       # run only gated code; a crash loop in these rolls the release back
NEEDS_NET = dict(hunt=("mast",), truth=("mast",), review=("mast", "exofop"), deep=("mast", "exofop"), refresh=("mast", "exofop"), sector_check=("mast",))
LOG_MAX = 20 * 2**20

def log(*a): print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)

def notify(msg):
    """systemd readiness / watchdog protocol (no dependency)."""
    p = os.environ.get("NOTIFY_SOCKET")
    if not p: return
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
        try: s.sendto(msg.encode(), "\0" + p[1:] if p[0] == "@" else p)
        except OSError as e: log("notify:", e)

class Worker:
    def __init__(self, kind):
        self.kind, self.proc, self.job, self.started = kind, None, None, 0.0
        self.crashes = collections.deque(maxlen=20)         # times of abnormal exits
        self.next_start = 0.0; self.asked = None; self.term_at = None
    @property
    def alive(self): return self.proc is not None and self.proc.poll() is None

class Supervisor:
    def __init__(self, cmds=None, cfg=None):
        self.cfg = cfg or OPS; self.cmds = cmds or {k: PY + v for k, v in CMD.items()}
        self.c = connect(); self.owner = f"{socket.gethostname()}:{os.getpid()}:{int(time.time())}"
        self.w = {k: Worker(k) for k in self.cmds}
        self.paused = {}                                     # kind -> reason (automatic pauses)
        self.grace = time.time()                             # heartbeats are not judged against anything before this
        self.net_open_at = 0.0; self.last_tick = time.time(); self.last_probe = 0.0; self.last_int = 0.0
        self.pool = cf.ThreadPoolExecutor(2); self.fut = None; self.fut_t = 0.0; self.int_fut = None
        self.acted = {}; self.exit = None; self.gpu_fails = 0; self.gpu_next = 0.0; self._gate = None

    # ---------- bookkeeping ----------
    def incident(self, probe, sev, action, result="", detail=""):
        log(f"[{sev}] {probe}: {action} {result}"); store.incident(self.c, probe, sev, action, result, detail)

    def allow(self, action, every_s):
        """Rate limit: True at most once per every_s for this action, also across supervisor restarts."""
        last = store.get(self.c, f"acted:{action}", 0)
        if time.time() - last < every_s: return False
        store.put(self.c, f"acted:{action}", time.time()); return True

    def close_dead_runs(self):
        n = store.close_dead_runs(self.c)
        if n: log(f"closed {n} runs whose process had ended")

    def startup(self):
        n = store.release_expired(self.c, self.owner)
        if n: self.incident("supervisor", "info", "released leases of the previous supervisor", n)
        self.close_dead_runs(); self.incident("supervisor", "info", "started", CODE.name[:12])

    # ---------- may this kind run now? ----------
    def gate_ok(self):
        if os.environ.get("VIC_DEV") == "1": return True
        if self._gate is None or (not self._gate[0] and time.time() - self._gate[1] > 600):
            ok = releases.gated(CODE); self._gate = (ok, time.time())
            if not ok: self.incident("gate", "critical", "hunt held: no passed gate for this code", CODE.name[:12])
        return self._gate[0]

    def blocked(self, kind, running=False):
        """Why this worker may not run, or None. A running job is not stopped for an outage: it postpones what it cannot do."""
        if not self.cfg["workers"].get("refresh" if kind == "sector_check" else kind, False): return "disabled"
        if store.get(self.c, f"pause:{kind}"): return "paused by operator"
        if kind in self.paused: return self.paused[kind]
        if kind in SCIENCE and not self.gate_ok(): return "no passed gate"
        for n in NEEDS_NET.get(kind, ()):
            if kind not in CONTINUOUS and not running and gates.breaker(self.c, n)["state"] == "open": return f"{n} unreachable"
        return None

    # ---------- start, stop, reap ----------
    def logfile(self, kind): return STATE / f"{kind}.log"

    def start(self, kind, note=None):
        w = self.w[kind]
        # This process is the only supervisor (file lock) and the worker is not running, so any lease left is stale.
        self.c.execute("UPDATE jobs SET state='interrupted', ended=?, note='stale lease', lease_owner=NULL WHERE kind=? AND state='leased'", (time.time(), kind))
        jid = store.enqueue(self.c, kind, note)
        if jid is None:                                      # queued by the operator, or left behind
            r = self.c.execute("SELECT id FROM jobs WHERE kind=? AND state='queued'", (kind,)).fetchone()
            if not r: return False
            jid = r[0]
        limit = self.cfg["heartbeat"].get(kind, 900)
        if not store.lease(self.c, jid, self.owner, limit): return False
        env = dict(os.environ, VIC_JOB=str(jid), VIC_LEASE_S=str(limit), PYTHONUNBUFFERED="1", PYTHONPATH=str(CODE))
        env.pop("NOTIFY_SOCKET", None); env.pop("WATCHDOG_USEC", None)
        with open(self.logfile(kind), "ab") as fh:
            w.proc = subprocess.Popen(self.cmds[kind], cwd=CODE, env=env, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.STDOUT,
                                      start_new_session=True)
        w.job, w.started, w.asked, w.term_at = jid, time.time(), None, None
        log(f"started {kind} (job {jid}, pid {w.proc.pid})"); return True

    def stop(self, kind, why):
        """Ask for a graceful stop; reap() escalates to SIGKILL after the grace period."""
        w = self.w[kind]
        if w.alive and w.term_at is None:
            w.asked, w.term_at = why, time.time(); log(f"stopping {kind}: {why}"); self._sig(w, signal.SIGTERM)

    def _sig(self, w, s):
        try:
            if s == signal.SIGTERM: w.proc.send_signal(s)    # the worker stops its own helpers
            else: os.killpg(w.proc.pid, s)
        except ProcessLookupError: pass

    def stop_all(self, why):
        for k in self.w: self.stop(k, why)
        while any(w.alive for w in self.w.values()):
            notify("WATCHDOG=1"); self.reap(schedule=False); time.sleep(0.2)
        self.reap(schedule=False)

    def reap(self, schedule=True):
        for kind, w in self.w.items():
            if w.proc is None: continue
            if w.alive:
                if w.term_at and time.time() - w.term_at > self.cfg["supervisor"]["stop_grace_s"]:
                    log(f"{kind} ignored the stop request: killing"); self._sig(w, signal.SIGKILL); w.term_at = time.time()
                continue
            code, pid = w.proc.returncode, w.proc.pid
            try: os.killpg(pid, signal.SIGKILL)              # helpers that outlived the worker
            except (ProcessLookupError, PermissionError): pass
            w.proc = None; asked = w.asked
            store.finish(self.c, w.job, code == 0 or (kind == "sector_check" and code == 10), code, asked, stopped=bool(asked))
            store.close_dead_runs(self.c, pid, stopped=bool(asked))
            self.after_exit(kind, w, code, asked)

    def after_exit(self, kind, w, code, asked):
        t = time.time()
        if asked: w.next_start = t; return
        if code == 0 or (kind == "sector_check" and code == 10):
            w.next_start = t + (6 * 3600 if kind == "truth" else 5)          # truth exits 0 when its targets are met
            if kind == "sector_check" and code == 10 and self.allow("refresh:new-sector", 12 * 3600):
                self.incident("new-sector", "info", "target refresh queued"); store.enqueue(self.c, "refresh", "new TESS sector")
            if kind == "refresh":
                self.stop("hunt", "new target queue and known-object list"); store.enqueue(self.c, "feed", "targets refreshed")
            return
        tail = self.tail(kind)
        if code == EXIT_GPU:
            self.incident("worker", "warning", f"{kind} stopped on a GPU error; checking the GPU before restarting", f"exit {code}", tail)
            r = probes.gpu(); self.gpu_result(r); w.next_start = t + 5
            if not r[0]: return                              # a GPU fault, not a code fault; with a healthy GPU it counts as a crash
        if code == EXIT_DB:
            self.incident("worker", "warning", f"{kind} stopped on a database error; checking the database", f"exit {code}", tail)
            r = probes.integrity(); self.integrity_result(r); w.next_start = time.time() + 5
            if not r[0]: return
        w.crashes.append(t); win = self.cfg["crash_loop"]["window_min"] * 60
        n = sum(x > t - win for x in w.crashes)
        delay = min(1800, 10 * 2 ** (n - 1)) if kind in CONTINUOUS else 600 * n
        w.next_start = t + delay
        self.incident("worker", "warning", f"{kind} crashed; restart in {delay} s", f"exit {code}, {n} in {win // 60} min", tail)
        if n >= self.cfg["crash_loop"]["restarts"]: self.crash_loop(kind, n, tail)

    def crash_loop(self, kind, n, tail=""):
        w = self.w[kind]
        if kind in SCIENCE and self.rollback(f"{kind} crashed {n} times"): return
        w.next_start = time.time() + 1800
        if self.allow(f"crashloop:{kind}", 3600):
            self.incident("crash-loop", "critical", f"{kind} held for 30 min", f"{n} crashes; no earlier release to fall back to", tail)

    def rollback(self, why):
        """Switch 'current' to the last release that passed the gate and let systemd start it. Each release is dropped once only."""
        if releases.current() != CODE.name: return False      # not running from a release (development, tests)
        bad = store.get(self.c, "bad_releases", []) + [CODE.name]
        target = releases.previous_gated(bad)
        if target is None or not self.allow("rollback", 1800): return False
        store.put(self.c, "bad_releases", bad); releases.switch(target, f"rollback: {why}")
        self.incident("crash-loop", "critical", f"rolled back {CODE.name[:12]} -> {target[:12]}", why); self.exit = 3; return True

    def tail(self, kind, n=1500):
        try:
            with open(self.logfile(kind), "rb") as fh:
                fh.seek(max(0, os.path.getsize(self.logfile(kind)) - n)); return fh.read().decode(errors="replace")
        except OSError: return ""

    # ---------- heartbeats ----------
    def heartbeats(self):
        t = time.time()
        for kind, w in self.w.items():
            if not w.alive or w.term_at: continue
            hb = (self.c.execute("SELECT heartbeat FROM jobs WHERE id=?", (w.job,)).fetchone() or [0])[0] or 0
            ref = max(hb, w.started, self.grace, self.net_open_at if kind in NEEDS_NET else 0)
            limit = self.cfg["heartbeat"].get(kind, 900)
            if t - ref > limit:
                self.incident("heartbeat", "warning", f"{kind} made no progress for {(t - ref) / 60:.0f} min; restarting", "", self.tail(kind))
                self.stop(kind, "no progress"); w.crashes.append(t)
                win = self.cfg["crash_loop"]["window_min"] * 60 + self.cfg["crash_loop"]["restarts"] * limit
                n = sum(x > t - win for x in w.crashes)
                if n >= self.cfg["crash_loop"]["restarts"]: self.crash_loop(kind, n, "no progress")
            elif kind in ("backup", "refresh", "daily", "sector_check", "review", "deep", "feed"):
                # jobs that cannot report often keep their lease while their process is within the limit
                self.c.execute("UPDATE jobs SET lease_expires=? WHERE id=?", (ref + limit, w.job))

    # ---------- what is due ----------
    def last_done(self, kind, ok_only=True):
        r = self.c.execute("SELECT MAX(ended) FROM jobs WHERE kind=? AND (state='done' OR (? AND state IN ('failed', 'stopped', 'interrupted')))",
                           (kind, not ok_only)).fetchone()[0]
        if r is None and kind == "refresh":
            p = STATE / "twomin_targets.parquet"; r = p.stat().st_mtime if p.exists() else 0
        return r or 0

    def due(self, kind, t):
        s = self.cfg["schedule"]
        if self.c.execute("SELECT 1 FROM jobs WHERE kind=? AND state='queued'", (kind,)).fetchone(): return True
        if kind in ("review", "deep"): return t - self.last_done(kind, ok_only=False) > s[f"{kind}_min"] * 60
        if kind == "sector_check": return t - self.last_done(kind) > s["new_sector_h"] * 3600
        if kind == "refresh": return t - self.last_done(kind) > s["refresh_days"] * 86400
        if kind == "daily": return t - self.last_done(kind) > s["daily_h"] * 3600
        if kind == "feed": return t - self.last_done(kind, ok_only=False) > self.cfg["feeder"]["feed_h"] * 3600
        if kind == "backup":
            age = t - self.last_done(kind)
            return age > 26 * 3600 or (age > 12 * 3600 and time.gmtime(t).tm_hour == s["backup_hour_utc"])
        return False

    def schedule(self):
        t = time.time()
        for kind, w in self.w.items():
            if w.alive:
                b = self.blocked(kind, running=True)
                if b and w.term_at is None: self.stop(kind, b)
                continue
            if w.proc is not None or t < w.next_start or self.exit is not None: continue
            if (kind in CONTINUOUS or self.due(kind, t)) and not self.blocked(kind): self.start(kind)

    # ---------- probes ----------
    def collect(self, want):
        """Probe thread: no decisions here, only measurements."""
        return {k: f() for k, f in want}

    def probe_start(self):
        t = time.time(); want = [("disk", probes.disk), ("ram", probes.ram)]
        if t >= self.gpu_next and any(self.cfg["workers"].get(k) for k in NEEDS_GPU): want.append(("gpu", probes.gpu))
        fresh = (store.get(self.c, "netfail:mast") or {}).get("t", 0) > self.last_probe
        for n in probes.SITES:
            # healthy sites every 5 min, or at once when a worker reports a failed download; open breakers on their own backoff
            if gates.breaker_due(self.c, n, t) and (gates.breaker(self.c, n)["fails"] or (n == "mast" and fresh) or t - self.acted.get(n, 0) > 300):
                self.acted[n] = t; want.append((n, lambda n=n: probes.site(n)))
        self.last_probe = t; self.fut, self.fut_t = self.pool.submit(self.collect, want), t

    def probe_results(self, res):
        c = self.c
        for k, r in res.items(): store.health(c, k, *r)
        if "gpu" in res: self.gpu_result(res["gpu"], recorded=True)
        for n in probes.SITES:
            if n in res:
                st, changed = gates.breaker_step(c, n, res[n][0])
                if changed: self.incident(n, "info" if st == "closed" else "warning", f"circuit breaker {st}", "", res[n][2])
        self.disk_result(res["disk"]); self.ram_result(res["ram"])
        for k, f in (("throughput", probes.throughput), ("queue", probes.queue_depth), ("errors", probes.errors)):
            r = f(c); store.health(c, k, *r); getattr(self, f"{k}_result")(r)
        h = self.w["hunt"] if "hunt" in self.w else None
        if h and h.alive and time.time() - h.started > 7200 and not self.net_open():
            n = store.requeue_stale_claims(c, 7200)
            if n: self.incident("queue", "info", "requeued stars claimed more than 2 h ago", n)
        self.rotate_logs()

    def net_open(self): return gates.breaker(self.c, "mast")["state"] == "open"

    def gpu_result(self, r, recorded=False):
        if not recorded: store.health(self.c, "gpu", *r)
        if r[0]:
            if self.gpu_fails:
                self.incident("gpu", "info", "GPU answers again; workers resume", f"after {self.gpu_fails} failed checks")
                for k in NEEDS_GPU: self.paused.pop(k, None)
            self.gpu_fails, self.gpu_next = 0, 0.0; return
        self.gpu_fails += 1; self.gpu_next = time.time() + min(900, 30 * 2 ** (self.gpu_fails - 1))
        if self.gpu_fails == 1:
            self.incident("gpu", "warning", "smoke kernel failed; GPU workers paused (a paused worker frees its GPU context)", "", r[2])
            for k in NEEDS_GPU: self.paused[k] = "GPU check failing"
        elif self.gpu_fails == 6:
            self.incident("gpu", "critical", "GPU still failing after 6 checks; still retrying every 15 min",
                          "needs a driver or Windows restart", r[2])

    def disk_result(self, r):
        if r[0]:
            for k in [k for k, v in self.paused.items() if v == "disk full"]: del self.paused[k]
            return
        if self.allow("disk-reclaim", 1800):
            freed = self.reclaim(); self.incident("disk", "warning", "below the floor: rotated logs and caches removed", f"{freed / 2**20:.0f} MiB freed", r)
        if not probes.disk()[0] and "hunt" not in self.paused:
            self.incident("disk", "critical", "still below the floor: hunt and truth paused", r[1])
            for k in NEEDS_GPU: self.paused.setdefault(k, "disk full")

    def reclaim(self):
        """Only things that are rebuilt automatically: rotated logs, download caches, old health rows."""
        before = disk_free(); home = os.path.expanduser("~")
        for p in STATE.glob("*.log.[0-9]"): p.unlink(missing_ok=True)
        for p in (".astropy/cache", ".cache/uv", ".cache/lightkurve", ".lightkurve"): shutil.rmtree(os.path.join(home, p), ignore_errors=True)
        store.prune(self.c, 3); return max(0, disk_free() - before)

    def ram_result(self, r):
        if not r[0]:
            self.acted["ram"] = self.acted.get("ram", 0) + 1
            if self.acted["ram"] == 2 and "truth" not in self.paused:
                self.incident("ram", "warning", "below the floor: truth campaign paused; the hunt lowers its own prefetch", r[1], r[2])
                self.paused["truth"] = "low memory"
        else:
            self.acted["ram"] = 0
            if self.paused.get("truth") == "low memory" and memory()[0] > 1.5 * ram_floor() + 2**30: del self.paused["truth"]

    def throughput_result(self, r):
        h = self.w.get("hunt")
        if r[0] or not h or not h.alive or time.time() - max(h.started, self.net_open_at, self.grace) < 4500 or self.net_open(): return
        if probes.queue_depth(self.c)[1] == 0: return
        if self.allow("restart:throughput", 3 * 3600):
            self.incident("throughput", "warning", "below the floor; hunt restarted", f"{r[1]} stars in the last hour"); self.stop("hunt", "low throughput")

    def queue_result(self, r):
        if not r[0] and self.cfg["workers"].get("feed") and self.allow("feed", 1800):
            self.incident("queue", "info", "less than a day of work queued; refilling from the next tier", r[1], r[2]); store.enqueue(self.c, "feed", "queue low")
        if r[1] < self.cfg["floors"]["queue_min"] and self.cfg["workers"].get("refresh") and self.allow("refresh:starved", 86400):
            self.incident("queue", "warning", "nearly empty; target refresh queued", r[1]); store.enqueue(self.c, "refresh", "queue starved")

    def errors_result(self, r):
        if r[0] or self.net_open(): return
        if self.allow("errors:restart", 3600):
            again = time.time() - store.get(self.c, "errors:last", 0) < 3 * 3600; store.put(self.c, "errors:last", time.time())
            self.incident("error-rate", "warning", "one error class above the limit; hunt restarted", f"{r[1]:.1%} of stars", r[2])
            if not (again and self.rollback(f"repeated {r[2]}")): self.stop("hunt", "error rate")

    def integrity_result(self, r):
        store.health(self.c, "integrity", *r)
        if r[0] is False:
            time.sleep(2); r = probes.integrity()            # a second opinion before replacing the database
            if r[0] is False: self.restore(r[2])
        store.put(self.c, "integrity:last", time.time())

    def restore(self, why):
        log("database is damaged:", why); self.stop_all("database restore"); self.c.close()
        try: src = backup.restore()
        except Exception as e:
            log("restore failed:", e); self.c = connect()
            self.incident("integrity", "critical", "restore failed", e, why)
            for k in SCIENCE: self.paused[k] = "database damaged"
            return
        self.c = connect(); store.release_expired(self.c, self.owner); store.close_dead_runs(self.c)
        for k in [k for k, v in self.paused.items() if v == "database damaged"]: del self.paused[k]
        self.incident("integrity", "critical", "database restored from the newest good backup; damaged copy kept", src.name, why)

    def rotate_logs(self):
        for p in list(STATE.glob("*.log")):
            if p.stat().st_size > LOG_MAX:                   # copy + truncate: the worker keeps its file handle (append mode)
                shutil.copyfile(p, p.with_suffix(".log.1")); os.truncate(p, 0)

    # ---------- main loop ----------
    def tick(self):
        t = time.time()
        if t - self.last_tick > 120: self.grace = t; log(f"clock jumped {t - self.last_tick:.0f} s (machine asleep?): heartbeats get a fresh start")
        self.last_tick = t
        if self.net_open(): self.net_open_at = t
        self.reap()
        if self.exit is not None: return
        self.heartbeats(); self.schedule()
        if self.fut is not None and self.fut.done():
            f, self.fut = self.fut, None; self.probe_results(f.result())
        elif self.fut is not None and t - self.fut_t > 900:
            self.incident("supervisor", "critical", "probe thread stuck; supervisor restarting"); self.exit = 4
        elif self.fut is None and t - self.last_probe >= self.cfg["supervisor"]["probe_s"]: self.probe_start()
        if self.int_fut is not None and self.int_fut.done():
            f, self.int_fut = self.int_fut, None; self.integrity_result(f.result())
        elif self.int_fut is None and t - store.get(self.c, "integrity:last", 0) > 86400 and t - self.last_int > 3600:
            self.last_int = t; self.int_fut = self.pool.submit(probes.integrity); store.prune(self.c)
        cur = releases.current()
        if cur and (releases.REL / CODE.name).is_dir() and cur != CODE.name: log("a new release is active: restarting"); self.exit = 0

    def run(self, stop):
        import sqlite3
        self.startup(); notify("READY=1"); fails = 0
        while not stop.is_set() and self.exit is None:
            try: self.tick(); fails = 0
            except sqlite3.DatabaseError as e:
                fails += 1; log("database error in supervisor:", repr(e))
                ok, _, msg = probes.integrity()
                if ok is False: self.restore(msg)
            except Exception as e:
                fails += 1; log("supervisor error:", traceback.format_exc())
                try: self.incident("supervisor", "warning", "internal error, continuing", repr(e), traceback.format_exc()) if fails < 3 else None
                except Exception: pass
            if fails > 20: self.exit = 5
            notify("WATCHDOG=1\nSTATUS=" + ", ".join(k for k, w in self.w.items() if w.alive))
            stop.wait(self.cfg["supervisor"]["tick_s"])
        notify("STOPPING=1"); self.stop_all("supervisor stopping")
        self.incident("supervisor", "info", "stopped", f"exit {self.exit or 0}")
        return self.exit or 0

def main():
    import fcntl
    from .stop import Stopper
    STATE.mkdir(parents=True, exist_ok=True)
    lock = open(STATE / "supervisor.lock", "w")
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: sys.exit("another supervisor is running on this data folder")
    stop = Stopper(); s = Supervisor(); code = s.run(stop)
    sys.stdout.flush(); os._exit(code)

if __name__ == "__main__": main()
