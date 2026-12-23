"""Injections and scrambles with trial switches on, on stars that no gate uses (decisions 0012, 0013, 0017).

  VIC_TRIAL_SWITCHES=transit_safe_filter,pink_sde_gate python tools/trial_campaign.py state/gate/<name>.db <hours> [inject] [scramble]

The gate's copies chose the rule, so they cannot also prove it. This takes the truth campaign's star order without the benchmark
stars, stores everything in its own database (nothing goes into the production one), computes LEO metrics, and resumes.
Read the result with tools/candidate_rules.py and tools/leo_tune.py --db."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import json, os, sqlite3, sys, time, numpy as np
from concurrent.futures import ThreadPoolExecutor
from vic import campaign as C, measure
from vic.config import DB, STATE, TRIAL_SWITCHES
from vic.db import connect, now
from vic.fetch import plan, download_star
from vic.known import load
from vic.leo import Pool
from vic.ops.store import is_network_error

def main():
    out, hours = sys.argv[1], float(sys.argv[2]); ni, ns = (int(x) for x in (sys.argv[3:5] if len(sys.argv) > 4 else (4, 12))); end = time.time() + 3600 * hours; os.nice(5)
    src = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); s = connect(out); rid = "trial-" + "+".join(TRIAL_SWITCHES); known = load(); leo = Pool(s, procs=5, max_pending=400)
    s.execute("CREATE TABLE IF NOT EXISTS trial(key TEXT PRIMARY KEY, value TEXT)"); s.execute("INSERT OR IGNORE INTO trial VALUES('switches', ?)", (rid,))
    if s.execute("SELECT value FROM trial WHERE key='switches'").fetchone()[0] != rid: sys.exit("this database belongs to other switches")
    gate = {json.loads(l)["tic"] for l in open(STATE / "benchmark.jsonl")}; n = 0
    with ThreadPoolExecutor(8) as pool, ThreadPoolExecutor(3) as prep:
        for tic in C.star_order(src):
            if time.time() > end: break
            if tic in gate or s.execute("SELECT 1 FROM truth_copies WHERE tic=? AND method='star'", (tic,)).fetchone(): continue
            row = dict(zip(C.COLS, src.execute(f"SELECT {','.join(C.COLS)} FROM targets WHERE tic=?", (tic,)).fetchone()))
            try:
                lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
                if lc is not None:
                    done = {(m.replace("-void", ""), k) for m, k in s.execute("SELECT method, k FROM truth_copies WHERE tic=?", (tic,))}
                    k = min(ns, measure.n_scrambles(lc)) if len(np.unique(lc["sector"])) <= 3 else ns; todo = [x for x in [("inject", i) for i in range(ni)] + [("scramble", i) for i in range(k)] if x not in done]
                    jobs = ((lambda x=x: next(C.copies(lc, row, known.get(tic, []), [x]))) for x in todo)
                    for m, i, d, p, kn in C.ahead(jobs, 4, prep): C.run_copy(s, rid, row, lc["meta"], m, i, d, p, kn, leo); leo.drain()
                s.execute("INSERT OR REPLACE INTO truth_copies(tic, method, k, run_id, utc) VALUES(?, 'star', 0, ?, ?)", (tic, rid, now())); n += 1
                if n % 20 == 0: print(n, "stars", dict(s.execute("SELECT method, COUNT(*) FROM truth_copies GROUP BY 1").fetchall()), flush=True)
            except Exception as e:
                print("skipped", tic, repr(e)[:150], flush=True); time.sleep(20 if is_network_error(e) else 0)
    leo.close(300); s.execute("PRAGMA wal_checkpoint(TRUNCATE)"); print("finished", n, "stars", flush=True)

if __name__ == "__main__":
    main()
