"""Truth campaign (decision 0011): injections and null copies searched with the live pipeline, off the hunt queue.

Stars are visited in a fixed pseudo-random order over every star the hunt can search. Each star yields up to
inject_per_star injections, scramble_per_star scrambles and one inverted copy. Every finished copy is committed with a
(star, method, k) row, so the campaign resumes where it stopped. It runs at low CPU priority and, while the hunt is running,
uses the GPU only for the configured share of the time."""
import hashlib, itertools, json, os, time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from .analyze import prepare, analyze, stellar
from .db import connect
from .fetch import plan, download_star
from .hunt import COLS, log
from .known import load as load_known
from .ops import store
from .ops.gates import wait_network
from .ops.platform import OPS
from .ops.stop import EXIT_DB, EXIT_GPU, Stopper, run_worker
from .provenance import Run
from . import measure, tce, truth
from .config import TRUTH

CFG = OPS["truth_campaign"]

def star_order(c):
    tics = [r[0] for r in c.execute("SELECT tic FROM targets WHERE sectors IS NOT NULL AND ra IS NOT NULL AND status IN ('DONE','QUEUED','CLAIMED')")]
    return sorted(tics, key=lambda t: hashlib.md5(f"{TRUTH['seed']}:campaign:{t}".encode()).digest())

def progress(c):
    r = dict(c.execute("SELECT method, COUNT(*) FROM truth_copies GROUP BY method").fetchall())
    return dict(injections=r.get("inject", 0), scrambles=r.get("scramble", 0), inverted=r.get("invert", 0), stars=r.get("star", 0))

def copies(lc, row, known, todo):
    """Yield (method, k, prepared light curve, injection parameters, known objects to pass to the search)."""
    tic = row["tic"]; rad, _, teff = stellar(lc["meta"], row)
    raw = truth.mask_known_raw(lc, known)        # nulls: known objects removed at their real times, before anything moves
    for method, k in todo:
        if method == "inject":
            x, p = measure.inject(lc, rad, teff, tic, k); kn = known
        elif method == "scramble":
            x, p, kn = (measure.scramble(raw, tic, k), None, []) if len(raw["t"]) > 1000 else (None, None, [])
        else:
            x, p, kn = truth.invert(raw), None, []
        yield method, k, (prepare(x, row) if x is not None else None), p, kn

def run_copy(c, run_id, row, meta, method, k, d, params, kn, leo=None):
    """Search one copy and store it in one transaction. Returns (GPU seconds, outcome or None)."""
    tic = row["tic"]; rad, _, teff = stellar(meta, row)
    if d is None or len(d["t"]) < 500:
        c.execute("INSERT OR REPLACE INTO truth_copies(tic, method, k, run_id, n_tce, n_candidate) VALUES(?,?,?,?,NULL,NULL)",
                  (tic, f"{method}-void", k, run_id))
        return 0.0, None
    res, sigs, dd = analyze(tic, d, meta, row, kn, keep_work=True)
    c.execute("BEGIN IMMEDIATE")
    try:
        inj, cls = None, {}
        if method == "inject":
            es, n = measure.coverage(dd, params)
            cls = measure.classify(params, sigs, res.get("peak1"), n)
            inj = measure.record_injection(c, run_id, tic, k, params, row, tce._v(res["cdpp_ppm"]), cls, es, n)
        out = tce.record(c, run_id, tic, method, k, sigs, injection_id=inj, injected=cls.get("_signal"))
        measure.record_copy(c, run_id, tic, method, k, sigs, res, dd)
        c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK"); raise
    if leo is not None:
        for tid, s in out: leo.submit(tid, s, rad, teff)
    return res.get("seconds", 0.0), cls.get("outcome")

def plan_star(c, tic, need_inj, need_scr):
    done = {(m.replace("-void", ""), k) for m, k in c.execute("SELECT method, k FROM truth_copies WHERE tic=?", (tic,))}
    if ("star", 0) in done: return []
    want = ([("inject", k) for k in range(CFG["inject_per_star"])] if need_inj else []) + \
           ([("scramble", k) for k in range(CFG["scramble_per_star"])] if need_scr else []) + \
           [("invert", k) for k in range(CFG["invert_per_star"])]
    return [x for x in want if x not in done]

def ahead(it, n, ex):
    """map() that keeps n results in flight."""
    q = [ex.submit(f) for f in itertools.islice(it, n)]
    while q:
        yield q.pop(0).result()
        for f in itertools.islice(it, 1): q.append(ex.submit(f))

def main():
    stop = Stopper()
    try: os.nice(10)
    except (AttributeError, OSError): pass
    with Run("truth") as run:
        code = _main(run, stop)
        if code: raise SystemExit(code)

def _main(run, stop, max_stars=None):
    c = connect(); heart = store.Heart(c); heart.beat("starting", force=True); known = load_known(); leo = None
    if CFG["leo"]:
        try:
            from .leo import Pool
            leo = Pool(c, procs=CFG["leo_procs"])
        except Exception as e: log("LEO shadow metrics unavailable:", repr(e))
    pool, prep = ThreadPoolExecutor(6), ThreadPoolExecutor(3)
    p = progress(c); log("truth campaign", p); visited, code = 0, 0
    for tic in star_order(c):
        if stop.is_set() or (max_stars and visited >= max_stars): break
        need_i, need_s = p["injections"] < CFG["injections"], p["scrambles"] < CFG["scrambles"]
        if not need_i and not need_s: log("campaign target reached", p); break
        todo = plan_star(c, tic, need_i, need_s)
        if not todo: continue
        wait_network(c, "mast", stop)
        if stop.is_set(): break
        row = dict(zip(COLS, c.execute(f"SELECT {','.join(COLS)} FROM targets WHERE tic=?", (tic,)).fetchone()))
        try:
            lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
            if lc is not None:
                if len(np.unique(lc["sector"])) <= 3:       # few distinct scrambles exist
                    todo = [x for x in todo if x[0] != "scramble" or x[1] < measure.n_scrambles(lc)]
                kn = known.get(tic, [])
                jobs = ((lambda x=x: next(copies(lc, row, kn, [x]))) for x in todo)
                for method, k, d, params, kn_ in ahead(jobs, 4, prep):
                    if stop.is_set(): break
                    s, outcome = run_copy(c, run.id, row, lc["meta"], method, k, d, params, kn_, leo)
                    run.count(method); heart.beat(f"{p['injections']} injections, {p['scrambles']} scrambles; TIC {tic}")
                    if method == "inject": p["injections"] += 1; run.count("recovered", int(outcome == "recovered"))
                    elif method == "scramble": p["scrambles"] += 1
                    if leo is not None: leo.drain()
                    if hunt_running(c): stop.wait(s * (1 - CFG["duty"]) / CFG["duty"])
            if not stop.is_set():
                c.execute("INSERT OR REPLACE INTO truth_copies(tic, method, k, run_id) VALUES(?, 'star', 0, ?)", (tic, run.id))
            visited += 1; run.count("stars"); heart.beat(force=True)
        except Exception as e:
            if store.is_gpu_error(e): log("GPU error:", repr(e)[:300]); code = EXIT_GPU; break
            if store.is_database_error(e): log("database error:", repr(e)[:300]); code = EXIT_DB; break
            log("star skipped", tic, store.error_class(e)); run.count("star_errors")
            if store.is_network_error(e): store.put(c, "netfail:mast", dict(t=time.time(), why=str(e)[:200])); stop.wait(20)
            else: c.execute("INSERT OR REPLACE INTO truth_copies(tic, method, k, run_id) VALUES(?, 'star', 0, ?)", (tic, run.id))
        if visited % 20 == 0: c.execute("UPDATE runs SET counts=? WHERE run_id=?", (json.dumps(run.counts), run.id))
    stop.set()
    if leo is not None and code != EXIT_DB: leo.close(60)
    prep.shutdown(wait=False, cancel_futures=True); pool.shutdown(wait=False, cancel_futures=True)
    return code

_hr = [0.0, False]
def hunt_running(c):
    if time.time() - _hr[0] > 15:
        _hr[:] = [time.time(), bool(c.execute("SELECT 1 FROM jobs WHERE kind='hunt' AND state='leased' AND lease_expires > ?", (time.time(),)).fetchone())]
    return _hr[1]

if __name__ == "__main__":
    run_worker(main)
