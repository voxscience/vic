"""Blind calibration runner (decision 0058). VIC_ROOT=~/calib-root, live release code, unchanged functions.
  run.py search   - download, detrend, search each star (known objects: none), store signals as the hunt does
  run.py review   - vic.review.run on every new CANDIDATE
  run.py deep     - deep checks (2 at a time, ExoFOP blinded in every process), then packaging (publish.run, ExoFOP blinded)
Each stage resumes where it stopped."""
import os, sys, json, time, random, traceback
assert os.environ.get("VIC_ROOT") == "~/calib-root"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calib_blind; calib_blind.patch()
from vic.db import connect, now
from vic import tce
RUN = "calib-0058"
sample = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample.preregistered.json")))["sample"]
def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)

def search():
    from concurrent.futures import ThreadPoolExecutor
    from vic.fetch import plan, download_star
    from vic.analyze import prepare, analyze
    from vic.plot import plot
    from vic.hunt import SIG_COLS, COLS
    from vic.ops.store import NetworkError
    c = connect(); tics = [x["tic"] for x in sample]; random.Random(58).shuffle(tics)    # groups interleaved
    with ThreadPoolExecutor(12) as pool:
        for i, tic in enumerate(tics):
            row = dict(zip(COLS, c.execute(f"SELECT {','.join(COLS)} FROM targets WHERE tic=?", (tic,)).fetchone()))
            if c.execute("SELECT status FROM targets WHERE tic=?", (tic,)).fetchone()[0] in ("DONE", "NODATA"): continue
            lc = None
            for k in range(4):
                try: lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool); break
                except NetworkError as e: log("network", tic, e); time.sleep(30 * (k + 1))
            d = prepare(lc, row) if lc is not None else None
            if d is None or len(d["t"]) < 500:
                c.execute("UPDATE targets SET status='NODATA', updated=? WHERE tic=?", (time.time(), tic)); c.commit(); log(i, tic, "NODATA"); continue
            try:
                res, sigs, dd = analyze(tic, d, lc["meta"], row, [], keep_work=False)
            except Exception:
                log(i, tic, "analyze error", traceback.format_exc().splitlines()[-1]); continue
            for s in sigs:
                s["plot"] = plot(tic, dd, s) if s["verdict"] in ("CANDIDATE", "SINGLE") else None; s["utc"], s["run_id"] = now(), RUN
            c.execute("BEGIN IMMEDIATE")
            ids = {id(s): c.execute(f"INSERT INTO signals({','.join(SIG_COLS)}) VALUES({','.join('?' * len(SIG_COLS))})",
                                    [tce._v(s.get(k)) for k in SIG_COLS]).lastrowid for s in sigs}
            c.execute("INSERT OR REPLACE INTO results(tic, nsec, npts, baseline_d, cdpp_ppm, nsignals, seconds, utc, note, run_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
                      (tic, None, res["npts"], res["baseline_d"],
                       tce._v(res["cdpp_ppm"]), res["nsignals"], res["seconds"], now(), "calibration", RUN))
            c.execute("UPDATE targets SET status='DONE', updated=? WHERE tic=?", (time.time(), tic)); c.execute("COMMIT")
            nc = sum(s["verdict"] == "CANDIDATE" and s["kind"] == "periodic" for s in sigs)
            log(i, tic, f"{len(sigs)} signals, {nc} periodic CANDIDATE")

def review():
    from vic import review as R
    R.run(only_new=True, run_id=RUN)

def deep():
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
    from vic import deep as D, publish
    c = connect()
    try: c.execute("ALTER TABLE reviews ADD COLUMN deep TEXT")
    except Exception: pass
    rows = c.execute("select r.signal_id, r.tic, r.fit, r.package from reviews r where r.package is not null and "
                     "((r.status in ('SHORTLIST','UPDATE') and r.deep is null) or r.status='INCOMPLETE')").fetchall()
    log(f"deep checks on {len(rows)} leads, 2 at a time")
    pool = ProcessPoolExecutor(2, mp_context=mp.get_context("spawn"), initializer=calib_blind.init)
    it, live = iter(rows), {}
    def submit():
        r = next(it, None)
        if r is not None: live[pool.submit(D._one, r)] = r
    submit(); submit()
    while live:
        done, _ = wait(live, timeout=60, return_when=FIRST_COMPLETED)
        for f in done:
            live.pop(f); D._store(c, *f.result(), RUN); c.commit(); submit()
    pool.shutdown(wait=True)
    publish.run()
    log("deep and packaging done")

if __name__ == "__main__":
    {"search": search, "review": review, "deep": deep}[sys.argv[1]]()
