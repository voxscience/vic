"""Evaluate the instrument-glitch veto before it may be switched on (decision log).

Share of signals the veto (glitch fraction >= 0.5) would remove in:
  - false alarms found in inverted / scrambled truth copies   (should be removed: higher is better),
  - injected planets recovered by the pipeline                 (must be kept: target under 1% lost),
  - pipeline CANDIDATE / WEAK / SINGLE signals                  (information; leave-one-out because they built the map).
Sectors per star come from star_sectors when recorded, otherwise from the camera footprint.
Writes state/glitch/eval.json."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import ROOT as DATA
import sys, json, pathlib, sqlite3, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vic import glitch

c = sqlite3.connect(DATA / "state" / "vic.db", timeout=60)
pos = dict((t, (ra, de)) for t, ra, de in c.execute("SELECT tic, ra, dec FROM targets WHERE ra IS NOT NULL"))
secs = {}
for t, s in c.execute("SELECT tic, sector FROM star_sectors"): secs.setdefault(t, []).append(s)

def share(rows, single=False, loo=False):
    f = []
    for t, P, t0, d in rows:
        if t not in pos or t0 is None or (not single and not P): continue
        f.append(glitch.fraction(*pos[t], None if single else P, t0, d or 3.0, secs.get(t), leave_one_out=loo))
    f = np.array(f)
    return dict(n=len(f), any_overlap=int((f > 0).sum()), vetoed=int((f >= 0.5).sum()),
                share_vetoed=float((f >= 0.5).mean()) if len(f) else None)

out = dict(
    false_alarms=share(c.execute("SELECT tic, period, t0, dur_h FROM falsealarms WHERE kind='periodic'").fetchall()),
    injections_recovered=share(c.execute("SELECT tic, rec_period, t0, dur_h FROM injections WHERE recovered=1").fetchall()),
    candidates=share(c.execute("SELECT tic, period, t0, dur_h FROM signals WHERE verdict='CANDIDATE' AND kind='periodic'").fetchall(), loo=True),
    weak=share(c.execute("SELECT tic, period, t0, dur_h FROM signals WHERE verdict='WEAK' AND kind='periodic' LIMIT 2000").fetchall(), loo=True),
    single=share(c.execute("SELECT tic, NULL, t0, dur_h FROM signals WHERE verdict='SINGLE'").fetchall(), single=True, loo=True))
(DATA / "state" / "glitch" / "eval.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
