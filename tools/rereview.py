"""Re-run the full second pass for chosen signals with the current (gated) code: review -> package (incl. verify,
difference image) -> deep checks (TRICERATOPS) -> publish (STRONG only). The previous reviews row is saved first to
state/rereview/<sid>_<utc>.json so the history stays auditable.
  .venv\\Scripts\\python.exe tools\\rereview.py SID [SID ...]"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, json, time, pathlib
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from vic.provenance import Run
from vic.db import connect, now
from vic.known import load as load_known
from vic import review, deep, publish
OUT = pathlib.Path(vpath("state/rereview")); OUT.mkdir(parents=True, exist_ok=True)
sids = [int(x) for x in sys.argv[1:]]
with Run("review", note="re-review " + ",".join(map(str, sids))) as run, ThreadPoolExecutor(12) as pool:
    c = connect(); known = load_known()
    cols = [x[1] for x in c.execute("PRAGMA table_info(signals)").fetchall()]
    rcols = [x[1] for x in c.execute("PRAGMA table_info(reviews)").fetchall()]
    for sid in sids:
        old = c.execute("select * from reviews where signal_id=?", (sid,)).fetchone()
        snap = OUT / f"{sid}_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
        snap.write_text(json.dumps(dict(zip(rcols, old)) if old else {}, indent=1, default=str)); run.output(snap, "previous review")
        row = c.execute("select id,tic,period,t0,dur_h,depth_ppm,snr from signals where id=?", (sid,)).fetchone()
        tic = row[1]
        status, score, reasons, fit, d = review.review_signal(c, row, pool, known)
        vrow = dict(zip(cols, c.execute("select * from signals where id=?", (sid,)).fetchone()))
        path = review.package(tic, sid, row, fit, reasons, d, vrow) if status in ("SHORTLIST", "UPDATE", "CAUTION") else None
        c.execute("insert or replace into reviews (signal_id,tic,status,score,reasons,fit,package,utc) values(?,?,?,?,?,?,?,?)",
                  (sid, tic, status, score, "; ".join(reasons), json.dumps(fit, default=float), path, now()))
        print(f"TIC {tic} s{sid}: review {status}; Rp={fit['rp_re']:.2f} ({fit.get('rstar_source')}) {'; '.join(reasons)}", flush=True)
        if status in ("SHORTLIST", "UPDATE"):
            st, dj = deep.run_one(c, sid, tic, json.dumps(fit, default=float), path, known)
            c.execute("update reviews set status=?, deep=? where signal_id=?", (st, json.dumps(dj, default=float), sid))
            print(f"TIC {tic} s{sid}: deep {st} FPP={dj.get('FPP')} NFPP={dj.get('NFPP')} {'; '.join(dj['reasons'])}", flush=True)
            run.log("rereview", sid=sid, review=status, deep=st)
    # publish.run() skips signals that already have an outbox package, so rebuild re-reviewed STRONG ones explicitly
    for sid in sids:
        r = c.execute("select signal_id, tic, fit, package, deep, status from reviews where signal_id=?", (sid,)).fetchone()
        if r and r[5] == "STRONG": print(publish.build(c, *r[:5]), flush=True)
    publish.index()
