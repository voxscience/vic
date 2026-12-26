"""Vic main loop: plan -> download (threads) -> GPU search -> vet -> SQLite. Runs until asked to stop."""
import json, queue, threading, time, traceback
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from .config import *
from .db import connect, now, supersede
from .fetch import plan, download_star, fetch_blobs, assemble
from .analyze import prepare, analyze, stellar
from .plot import plot
from . import report, truth, glitch, tce
from .provenance import Run
from .ops import store
from .ops.gates import Prefetch, wait_network
from .ops.platform import OPS
from .ops.stop import EXIT_DB, EXIT_GPU, Stopper, run_worker


def log(*a):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)

_IDLE = threading.Event()      # nothing left to search: waiting is healthy
# Decision 0044: the hunt runs in LANES processes (one GPU context each), lane k searching the stars with tic % LANES == k.
# Lane 0 is the supervised worker; it starts the other lanes and stops with them. LANES = 1 is the v3 hunt.
LANE, LANES = 0, max(1, int(OPS["hunt"].get("lanes", 1)))
SHARD = "(? = 1 OR tic % ? = ?)"
def shard(): return (LANES, LANES, LANE)
COLS = ("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors")

def planner(plq, stop):
    c = connect()
    while not stop.is_set():
        try:
            wait_network(c, "mast", stop)
            rows = c.execute(f"SELECT {','.join(COLS)} FROM targets WHERE status='QUEUED' AND {SHARD} ORDER BY priority DESC LIMIT ?",
                             (*shard(), BATCH_QUERY)).fetchall()
            if not rows:
                if not _IDLE.is_set(): log("queue empty; waiting for the next target refresh")
                _IDLE.set(); stop.wait(60); continue
            _IDLE.clear()
            c.executemany("UPDATE targets SET status='CLAIMED', updated=? WHERE tic=?", [(time.time(), r[0]) for r in rows])
        except Exception as e:
            log("planner error", repr(e)); stop.wait(10); continue
        for r in rows:
            row = dict(zip(COLS, r))
            try: item = (row, plan(r[0], r[7], r[8], r[9]), None)
            except Exception as e: item = (row, None, e)
            while not stop.is_set():
                try: plq.put(item, timeout=1); break
                except queue.Full: pass

def _prep_job(blobs, row):
    """P1: parse + join + bin + detrend in a worker process (off the hunt's GIL). Returns what the search needs."""
    t = time.perf_counter()
    lc = assemble(blobs)
    if lc is None: return None
    d = prepare(lc, row)
    return d, lc["meta"], (lc["n2min"], lc["nffi"]), lc.get("camccd", {}), time.perf_counter() - t

def downloader(plq, readyq, pool, stop, gate, procs=None):
    c = connect()
    while not stop.is_set():
        try: row, plist, err = plq.get(timeout=1)
        except queue.Empty: continue
        gate.acquire(stop)                       # fewer stars in memory when RAM is short; never fewer than two
        wait_network(c, "mast", stop)
        if stop.is_set(): return
        out = (row, None, {}, (0, 0), [], {}, err, {})
        if err is None:
            try:
                tm = {}; q = time.perf_counter()
                blobs = fetch_blobs(plist, pool) if plist else None
                tm["fetch"] = time.perf_counter() - q
                if blobs is not None and procs is not None and not TRUTH["enabled"]:
                    q = time.perf_counter(); r = procs.submit(_prep_job, blobs, row).result()
                    tm["prep_wall"] = time.perf_counter() - q
                    if r is not None:
                        d, meta, n, camccd, tm["prep"] = r
                        out = (row, d, meta, n, [], camccd, None, tm)
                elif blobs is not None:
                    q = time.perf_counter(); lc = assemble(blobs)
                    if lc is not None:
                        extras = truth_copies(row, lc) if TRUTH["enabled"] else []
                        out = (row, prepare(lc, row), lc["meta"], (lc["n2min"], lc["nffi"]), extras, lc.get("camccd", {}), None, tm)
                    tm["prep"] = tm["prep_wall"] = time.perf_counter() - q
            except Exception as e:
                out = (row, None, {}, (0, 0), [], {}, e, {})
        readyq.put(out)

_KNOWN = {}   # catalogued objects per TIC, filled at start (used to mask them before scrambling/inverting)

def truth_copies(row, lc):
    """Extra copies of this star's own light curve for the truth meter (see truth.py)."""
    out, tic = [], row["tic"]
    rad, _, teff = stellar(lc["meta"], row)
    for method in ("inject", "invert", "scramble"):
        if not truth.selected(tic, method): continue
        try:
            if method == "inject":
                lci, params = truth.inject(lc, rad, teff, tic)
            elif method == "invert":
                lci, params = truth.invert(truth.mask_known_raw(lc, _KNOWN.get(tic))), None
            else:
                lci, params = truth.scramble(truth.mask_known_raw(lc, _KNOWN.get(tic)), tic), None
            if lci is not None:
                out.append((method, prepare(lci, row), params))
        except Exception as e:
            log("truth copy error", tic, method, repr(e))
    return out

SIG_COLS = ["tic", "rank", "kind", "period", "t0", "dur_h", "depth_ppm", "snr", "sde", "ntr", "rp_re", "odd_even_sig",
            "secondary_sig", "max_single_frac", "centroid_sig", "dur_ratio", "known", "verdict", "flags", "plot", "utc", "run_id"]

def same_signal(c, tic, s):
    """Decision 0047: a re-search on unchanged data and code reproduces a signal bit for bit. Returns the id of the stored
    identical signal (same kind, verdict, known label, flags, period, epoch, duration, depth and SNR), else None, so the same
    detection is not written, reviewed and deep-checked again (and gets no extra TRICERATOPS draw)."""
    r = c.execute("SELECT id FROM signals WHERE tic=? AND kind IS ? AND verdict IS ? AND coalesce(known,'') IS ? "
                  "AND coalesce(flags,'') IS ? AND period IS ? AND t0 IS ? AND dur_h IS ? AND depth_ppm IS ? AND snr IS ? "
                  "ORDER BY id DESC LIMIT 1",
                  [tic] + [tce._v(s.get(k)) for k in ("kind", "verdict")] + [tce._v(s.get("known")) or "", tce._v(s.get("flags")) or ""]
                  + [tce._v(s.get(k)) for k in ("period", "t0", "dur_h", "depth_ppm", "snr")]).fetchone()
    return r[0] if r else None

def search_star(c, run, item, known, leo):
    row, d, meta, (n2, nf), extras, camccd, err, tm = item
    tic = row["tic"]
    for k, v in tm.items(): run.count(f"t_{k}", round(v, 4))
    if err is not None: raise err
    for sec, (cam, ccd) in camccd.items():
        c.execute("INSERT OR REPLACE INTO star_sectors(tic, sector, camera, ccd) VALUES(?,?,?,?)", (tic, sec, cam, ccd))
    if d is None or len(d["t"]) < 500:
        c.execute("UPDATE targets SET status='NODATA', updated=? WHERE tic=?", (time.time(), tic)); return
    pc = time.perf_counter; q = pc()
    res, sigs, dd = analyze(tic, d, meta, row, known.get(tic, []), keep_work=True)
    run.count("t_analyze", round(pc() - q, 4))
    for k, v in res.get("t", {}).items(): run.count(f"t_an_{k}", round(v, 4))
    q = pc()
    for s in sigs:
        if s["kind"] == "single" and row.get("ra") is not None:
            # Label (never reject) single events that land in a flagged instrument-event window (decision 0005).
            try:
                if glitch.fraction(row["ra"], row["dec"], None, s["t0"], s.get("dur_h") or 3.0, sorted(camccd) or None) >= 0.5:
                    s["flags"] = ",".join(x for x in (s.get("flags"), "instrument-event-window") if x)
                    run.count("singles_in_glitch_windows")
            except Exception:
                pass
        s["plot"] = plot(tic, dd, s) if s["verdict"] in ("CANDIDATE", "SINGLE") else None
        s["utc"], s["run_id"] = now(), run.id
    run.count("t_plot_glitch", round(pc() - q, 4)); q = pc()
    # One transaction per star: a crash never leaves a star half written (and later searched and written twice).
    c.execute("BEGIN IMMEDIATE")
    try:
        ids = {}
        for s in sigs:
            same = same_signal(c, tic, s)     # decision 0047
            if same: ids[id(s)] = same; run.count("signals_unchanged"); continue
            ids[id(s)] = c.execute(f"INSERT INTO signals({','.join(SIG_COLS)}) VALUES({','.join('?' * len(SIG_COLS))})",
                                   [tce._v(s.get(k)) for k in SIG_COLS]).lastrowid
        ns, nr = supersede(c, tic, ids.values(), run.id)      # decision 0109: the newest search of a star is the current one
        if ns: run.count("signals_superseded", ns); run.count("reviews_superseded", nr)
        tces = tce.record(c, run.id, tic, "real", 0, sigs, signal_ids=ids)
        c.execute("INSERT OR REPLACE INTO results(tic, nsec, npts, baseline_d, cdpp_ppm, nsignals, seconds, utc, note, run_id) "
                  "VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (tic, n2 + nf, res["npts"], res["baseline_d"], tce._v(res["cdpp_ppm"]), res["nsignals"], res["seconds"], now(),
                   f"2min={n2} ffi={nf} detrend={'/'.join(map(str, d.get('detrend', ('median', 1.0))))}"
                   + (f" {res['note']}" if res.get("note") else ""), run.id))
        c.execute("UPDATE targets SET status='DONE', updated=? WHERE tic=?", (time.time(), tic))
        store.star_ok(c, tic)
        c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK"); raise
    run.count("t_write", round(pc() - q, 4)); q = pc()
    rad, _, teff = stellar(meta, row)
    for tid, s in tces:
        if leo is not None: leo.submit(tid, s, rad, teff)
        if s["verdict"] == "CANDIDATE":
            log(f"CANDIDATE TIC {tic} P={s['period']:.4f} d depth={s['depth_ppm']:.0f} ppm SNR={s['snr']:.1f}")
            run.log("candidate", tic=tic, period=s["period"], depth_ppm=s["depth_ppm"], snr=s["snr"])
            run.count("candidates")
    run.count("t_leo_submit", round(pc() - q, 4))
    # Truth meter inside the hunt (v2 sampling; off in v3, where the campaign worker does this).
    for method, dx, params in extras:
        if dx is None or len(dx["t"]) < 500: continue
        rx, sx, _ = analyze(tic, dx, meta, row, known.get(tic, []))
        if method == "inject":
            ok = truth.record_injection(c, run.id, tic, params, row, rx["cdpp_ppm"], sx, rx.get("peak1"))
            run.count("injections"); run.count("injections_recovered", ok)
        else:
            run.count(f"{method}_stars"); run.count(f"{method}_false_candidates", truth.record_falsealarms(c, run.id, tic, method, sx))
            truth.record_nullpeak(c, run.id, tic, method, rx, dx)
    run.count("stars_done")

def lanes_start(stop, codebox):
    """Lane 0: start lanes 1..LANES-1 and watch them. A lane that ends on its own stops the whole hunt with its exit code,
    so the supervisor restarts every lane (on a clean GPU context when the code says so)."""
    import os, subprocess, sys
    env = {k: v for k, v in os.environ.items() if k not in ("VIC_JOB",)}      # only lane 0 holds the job lease and heartbeat
    procs = [subprocess.Popen([sys.executable, "-W", "ignore", "-m", "vic.hunt", "--lane", str(k)], env=env)
             for k in range(1, LANES)]
    log(f"hunt lanes: {LANES} (lane 0 here; lanes 1-{LANES - 1} pids {[p.pid for p in procs]})")
    def watch():
        while not stop.is_set():
            for p in procs:
                r = p.poll()
                if r is not None and not stop.is_set():
                    log(f"hunt lane pid {p.pid} ended with exit {r}: stopping all lanes"); codebox.append(r or 1); stop.set()
            stop.wait(2)
    threading.Thread(target=watch, daemon=True).start()
    return procs

def lanes_stop(procs):
    for p in procs:
        if p.poll() is None: p.terminate()
    for p in procs:
        try: p.wait(120)
        except Exception: p.kill()

def main():
    import sys
    global LANE
    if "--lane" in sys.argv: LANE = int(sys.argv[sys.argv.index("--lane") + 1])
    stop = Stopper(); codebox, procs = [], []
    if LANE == 0 and LANES > 1: procs = lanes_start(stop, codebox)
    try:
        with Run("hunt") as run:
            if LANES > 1: run.log("lane", lane=LANE, lanes=LANES)
            code = _main(run, stop)
    finally:
        lanes_stop(procs)
    code = code or (codebox[0] if codebox else 0)
    if code: raise SystemExit(code)

def _main(run, stop):
    c = connect(); heart = store.Heart(c); heart.beat("starting", force=True)
    c.execute(f"UPDATE targets SET status='QUEUED' WHERE status='CLAIMED' AND {SHARD}", shard())     # one process per lane (job lease)
    from .known import load as load_known_all
    known = load_known_all(); _KNOWN.update(known)
    leo = None
    try:
        from .leo import Pool
        leo = Pool(c, procs=max(1, OPS["hunt"]["leo_procs"] // LANES), max_pending=400, block=False)
    except Exception as e:
        log("LEO shadow metrics unavailable:", repr(e))
    plq, readyq = queue.Queue(maxsize=2 * BATCH_QUERY), queue.Queue()
    gate = Prefetch(PREFETCH_STARS, log)
    pool = ThreadPoolExecutor(DOWNLOAD_THREADS)
    procs = None
    if OPS["hunt"].get("prep_procs", 0) > 0:          # P1: light-curve preparation in worker processes
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor
        procs = ProcessPoolExecutor(OPS["hunt"]["prep_procs"], mp_context=multiprocessing.get_context("spawn"))
    threading.Thread(target=planner, args=(plq, stop), daemon=True).start()
    for _ in range(OPS["hunt"].get("download_workers", 4)):
        threading.Thread(target=downloader, args=(plq, readyq, pool, stop, gate, procs), daemon=True).start()
    log("Vic started", run.id)
    n, last_report, t_start, code = 0, 0, time.time(), 0
    while not stop.is_set():
        q = time.perf_counter()
        try: item = readyq.get(timeout=1); run.count("t_wait", round(time.perf_counter() - q, 4))
        except queue.Empty:
            run.count("t_wait", round(time.perf_counter() - q, 4))
            if leo is not None: leo.drain()
            if _IDLE.is_set() and gate.held == 0: heart.beat("idle: target queue is empty")
            continue
        gate.release(); tic = item[0]["tic"]
        try:
            search_star(c, run, item, known, leo)
            n += 1; heart.beat(f"{n} stars this run; last TIC {tic}")
        except Exception as e:
            if store.is_gpu_error(e):
                c.execute("UPDATE targets SET status='QUEUED' WHERE tic=?", (tic,))
                log("GPU error: stopping so the supervisor can restart on a clean GPU context:", repr(e)[:300]); code = EXIT_GPU; break
            if store.is_database_error(e):
                log("database error: stopping:", repr(e)[:300]); code = EXIT_DB; break
            net = store.is_network_error(e)
            st = store.star_error(c, tic, e); run.count("star_errors")
            log("network error" if net else "analysis error", tic, st, store.error_class(e) if not net else str(e)[:160])
            if not net:                                      # F6: the class alone cannot be debugged; keep where it happened
                import traceback; log("".join(traceback.format_exception(type(e), e, e.__traceback__, limit=-6)).rstrip())
            if net: store.put(c, "netfail:mast", dict(t=time.time(), why=str(e)[:200]))
        if leo is not None: leo.drain()
        if time.time() - last_report > 300:
            last_report = time.time()
            c.execute("UPDATE runs SET counts=? WHERE run_id=?", (json.dumps(run.counts), run.id))
            try:
                if LANE == 0: report.write(c, n / (time.time() - t_start) * 3600 * LANES)
            except Exception:
                log("report error", traceback.format_exc().splitlines()[-1])
    stop.set()
    log("stopping: finishing shadow metrics, returning claimed stars to the queue")
    if leo is not None and code != EXIT_DB: leo.close(45)
    if code != EXIT_DB: c.execute(f"UPDATE targets SET status='QUEUED' WHERE status='CLAIMED' AND {SHARD}", shard())
    pool.shutdown(wait=False, cancel_futures=True)
    if procs is not None: procs.shutdown(wait=False, cancel_futures=True)
    c.execute("UPDATE runs SET counts=? WHERE run_id=?", (json.dumps(run.counts), run.id))
    return code

if __name__ == "__main__":
    run_worker(main)
