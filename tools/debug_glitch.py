import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import ROOT as DATA
import sys, pathlib, sqlite3, numpy as np, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from vic import glitch
c = sqlite3.connect(DATA / "state" / "vic.db", timeout=60)
pos = dict((t, (ra, de)) for t, ra, de in c.execute("SELECT tic, ra, dec FROM targets WHERE ra IS NOT NULL"))
for v, kind in (("SINGLE", "single"), ("WEAK", "periodic"), ("CANDIDATE", "periodic")):
    rows = c.execute("SELECT tic, period, t0, dur_h, ntr FROM signals WHERE verdict=? LIMIT 3000", (v,)).fetchall()
    f = np.array([glitch.fraction(*pos[t], P if kind == "periodic" else None, t0, d) for t, P, t0, d, _ in rows if t in pos])
    print(v, len(f), "any>0:", int((f > 0).sum()), ">=0.25:", int((f >= 0.25).sum()), ">=0.5:", int((f >= 0.5).sum()))
# How concentrated are SINGLE events in flagged bins? (the bins were built partly from them)
