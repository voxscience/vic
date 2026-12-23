"""Pull each lead's ExoFOP record: TOIs/CTOIs (period, epoch, disposition), confirmed planets, notes, observations."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import json, sqlite3, requests, sys
c = sqlite3.connect(vpath("state/vic.db"))
rows = c.execute("select tic, fit from reviews where status in ('SHORTLIST','UPDATE','CAUTION')").fetchall()
for tic, fit in rows:
    f = json.loads(fit)
    j = requests.get(f"https://exofop.ipac.caltech.edu/tess/target.php?id={tic}&json", timeout=60).json()
    print(f"\n=== TIC {tic}  ours: P={f['period']:.5f} epoch={f['epoch_bjd']:.4f} depth={f['depth_ppm']:.0f}")
    b = j.get("basic_info", {})
    print("  confirmed:", b.get("confirmed_planets"), "| contamination:", b.get("tic_contamination_ratio"))
    for t in j.get("tois", []):
        keys = {k: t.get(k) for k in ("toi", "ctoi", "disp_tess", "disp_tfop", "period", "period_unc", "epoch", "depth_ppm",
                                      "depth_mmag", "duration", "source", "comments", "notes") if t.get(k)}
        print("  TOI:", keys)
    for t in j.get("ctois", []):
        print("  CTOI:", {k: v for k, v in t.items() if v and k in ("ctoi", "period", "epoch", "depth_ppm", "duration", "disp_tfop",
                                                                  "user_disp", "notes", "comments", "source", "candidate_name")})
    for sec in ("planet_parameters", "obs_notes", "imaging", "spectroscopy", "time_series"):
        v = j.get(sec)
        if v:
            print(f"  {sec}: {len(v)} entries;", json.dumps(v)[:600])
    if "--keys" in sys.argv:
        print("  keys:", list(j.keys()))
