"""Full-frame difference images (decision 0016) for every lead that needs one before it can count as vetted: passed the review, and
rejected by nothing except TRICERATOPS. Works on a private copy of the live database; the live data are only read.

  VIC_ROOT=<private root> python tools/lead_images.py <live database> [processes]"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import json, sqlite3, sys, time
from multiprocessing import get_context
from vic.config import ROOT, STATE, DB

def leads(c):
    L = []
    for i, st, d in c.execute("SELECT signal_id, status, deep FROM reviews WHERE status IN ('STRONG','SHORTLIST','OUTBOX','INCOMPLETE','DEMOTED')"):
        R = [str(x) for x in (json.loads(d or "{}").get("reasons") or [])]
        if st == "DEMOTED" and (not R or any(not x.startswith("TRICERATOPS") for x in R)): continue
        L.append((("STRONG", "SHORTLIST", "INCOMPLETE", "OUTBOX", "DEMOTED").index(st), i))
    return [i for _, i in sorted(L)]

def one(i):
    from vic import ffi_diff as F
    from vic.db import connect
    c = connect()
    if c.execute("SELECT 1 FROM ffi_diff WHERE signal_id=? AND source='signal'", (i,)).fetchone(): return None
    tic, ra, dec, P, t0, dur, dep, tm, st = c.execute("SELECT s.tic, t.ra, t.dec, s.period, s.t0, s.dur_h, s.depth_ppm, t.tmag, r.status FROM signals s JOIN targets t ON t.tic=s.tic JOIN reviews r ON r.signal_id=s.id WHERE s.id=?", (i,)).fetchone()
    oth = [(p, e - 2457000, d / 24) for p, e, d in c.execute("SELECT period, t0, dur_h FROM signals WHERE tic=? AND id<>? AND period > 0", (tic, i))]
    for k in range(3):
        try: r = F.run(tic, ra, dec, P, t0 - 2457000, dur / 24, oth, expect=F.expected_flux(dep / 1e6, tm) if dep and tm else None); break
        except Exception as e: why = repr(e)[:120]; time.sleep(30 * (k + 1))
    else: return f"TIC {tic} {st} FAILED {why}"
    F.save(c, i, tic, "signal", r, None, None); b = r["best"] or {}
    return f"TIC {tic} {st} P={P:.3f} {r['verdict']} offset={b.get('offset_arcsec') or -1:.1f} quality={b.get('quality') or -1:.2f} far={r.get('far')} ghost={r.get('ghost')} {r['seconds']} s"

if __name__ == "__main__":
    live = _p.Path(sys.argv[1]); assert DB.resolve() != live.resolve(), "set VIC_ROOT to a private folder"
    if not DB.exists():
        STATE.mkdir(parents=True, exist_ok=True); a, b = sqlite3.connect(f"file:{live}?mode=ro", uri=True), sqlite3.connect(DB); a.backup(b); a.close(); b.close()
        (STATE / "sectors.json").write_bytes((live.parent / "sectors.json").read_bytes())
    from vic.db import connect
    L = leads(connect()); print(len(L), "leads", flush=True)
    with get_context("spawn").Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 3) as p:
        for n, m in enumerate(p.imap(one, L), 1):
            if m: print(f"{n}/{len(L)}", m, flush=True)
