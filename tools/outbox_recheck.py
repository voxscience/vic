"""Re-check every AWAITING_APPROVAL outbox item against ExoFOP right now (someone may have posted since packaging).
Prior report found -> manifest status CHECK_PRIOR with details. Prints one JSON line per item for the scheduled task."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import ROOT as DATA, vpath
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from vic.deep import exofop, prior_reports
from vic.known import alias
from vic.db import now

OUTBOX = pathlib.Path(vpath("outbox"))
ROOT = OUTBOX.parent

# Health: is the hunt moving, is the hourly review running, did it error?
import time, sqlite3
problems = []
st = json.load(open(DATA / "state" / "status.json"))
age_status = (time.time() - (DATA / "state" / "status.json").stat().st_mtime) / 3600
if age_status > 1: problems.append(f"hunt status not updated for {age_status:.1f} h (hunt may be stopped)")
rl = DATA / "state" / "review.log"
age_rev = (time.time() - rl.stat().st_mtime) / 3600 if rl.exists() else 99
if age_rev > 3: problems.append(f"hourly review has not run for {age_rev:.1f} h")
errs = sum(1 for l in open(rl, errors="ignore") if l.startswith("review error")) if rl.exists() else 0
if errs: problems.append(f"{errs} review errors in the last run (see state/review.log)")
db = sqlite3.connect(DATA / "state" / "vic.db", timeout=60)
backlog = db.execute("select count(*) from signals s where verdict='CANDIDATE' and not exists (select 1 from reviews r where r.signal_id=s.id)").fetchone()[0]
if backlog > 300: problems.append(f"{backlog} candidates waiting for review")
print(json.dumps(dict(health="PROBLEM" if problems else "OK", problems=problems, stars_done=st["queue"].get("DONE"),
                      stars_per_hour=st.get("stars_per_hour"), disk_free_gib=st.get("disk_free_gib"), review_backlog=backlog)))
for mf in sorted(OUTBOX.glob("*/manifest.json")):
    m = json.load(open(mf))
    if m["status"] != "AWAITING_APPROVAL":
        print(json.dumps(dict(tic=m["tic"], status=m["status"], dir=str(mf.parent)))); continue
    j, notes, flags, params = exofop(m["tic"])
    prior = prior_reports(j)
    for p in params:
        try: kp = float(p["per"])
        except (TypeError, ValueError): continue
        if alias(m["period"], kp, tol=0.003) is not None:
            prior.append(dict(kind="planet_parameters", who=p.get("puser"), date=p.get("pdate"), what=f"P = {kp}"))
    m["last_exofop_check"] = now()
    if prior:
        m["status"] = "CHECK_PRIOR"; m["prior_reports"] = prior
    mf.write_text(json.dumps(m, indent=1, default=str))
    print(json.dumps(dict(tic=m["tic"], status=m["status"], period=m["period"], depth_ppm=round(m["depth_ppm"]), rp_re=round(m["rp_re"], 2),
                          notice_draft=m.get("notice_draft"), dir=str(mf.parent), prior=prior, next_transits=m["next_transits"][:2])))
