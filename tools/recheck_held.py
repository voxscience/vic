"""Re-run the deep checks (production deep.run_one, decision 0007 fix) for outbox packages held as
CHECKS_INCOMPLETE. STRONG ones are re-packaged by publish (status back to AWAITING_APPROVAL); others are recorded
with their new status and the manifest says why."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import ROOT as DATA
import sys, json, glob, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from vic.db import connect
from vic.known import load as load_known
from vic import deep, publish
c = connect(); known = load_known()
for p in sorted(glob.glob(str(DATA / "outbox" / "*" / "manifest.json"))):
    m = json.load(open(p))
    want = ("HELD_INCOMPLETE",) if "incomplete-only" in sys.argv else ("CHECKS_INCOMPLETE",)
    if m.get("status") not in want: continue
    sid, tic = m["signal_id"], m["tic"]
    _, _, fit, pkg = c.execute("select signal_id, tic, fit, package from reviews where signal_id=?", (sid,)).fetchone()
    status, d = deep.run_one(c, sid, tic, fit, pkg, known)
    c.execute("update reviews set status=?, deep=? where signal_id=?", (status, json.dumps(d, default=float), sid))
    print(f"TIC {tic} s{sid}: {status} FPP={d.get('FPP')} NFPP={d.get('NFPP')} {'; '.join(d['reasons'])}", flush=True)
    if status != "STRONG":
        m["status"] = f"HELD_{status}"; m["hold_reason"] = (m.get("hold_reason", "") + f" | recheck: {status} "
                                                           f"{'; '.join(d['reasons']) or d.get('incomplete', '')}")[:500]
        open(p, "w").write(json.dumps(m, indent=1, default=str))
print(publish.run(), flush=True)   # re-packages the STRONG ones
publish.index()
