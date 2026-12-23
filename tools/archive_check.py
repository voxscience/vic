"""Cross-match outbox packages with the NASA Exoplanet Archive (confirmed planets, pscomppars) within 10 arcsec
and compare periods (alias-aware). Catches planets found outside TESS (ground surveys, K2, RV) that are not in
the TOI list Vic masks. Writes state/archive_check.json."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sqlite3, json, glob, requests, io, pandas as pd
c = sqlite3.connect(vpath("state/vic.db"), timeout=60)
TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
out = []
for p in sorted(glob.glob(vpath("outbox/*/manifest.json"))):
    m = json.load(open(p)); f = json.loads(c.execute("select fit from reviews where signal_id=?", (m["signal_id"],)).fetchone()[0])
    import math
    dr = 0.00278; dra = dr / max(math.cos(math.radians(f["dec"])), 0.01)
    q = (f"select pl_name,hostname,pl_orbper,pl_rade,disc_facility,disc_year from pscomppars where "
         f"ra between {f['ra'] - dra} and {f['ra'] + dra} and dec between {f['dec'] - dr} and {f['dec'] + dr}")
    try:
        r = requests.get(TAP, params=dict(query=q, format="csv"), timeout=60); d = pd.read_csv(io.StringIO(r.text))
    except Exception as e:
        out.append(dict(tic=m["tic"], sid=m["signal_id"], error=repr(e)[:100])); continue
    hits = []
    for x in d.itertuples():
        per = x.pl_orbper; ratio = (m["period"] / per) if per and per == per else None
        same = ratio is not None and any(abs(ratio * n - k) < 0.003 * k for n in range(1, 6) for k in range(1, 6))
        hits.append(dict(planet=x.pl_name, period=per, rade=x.pl_rade, facility=x.disc_facility, year=x.disc_year, same_period=same))
    out.append(dict(tic=m["tic"], sid=m["signal_id"], period=round(m["period"], 4), status=m.get("status"), archive=hits))
    if hits: print(m["tic"], m["signal_id"], round(m["period"], 4), hits, flush=True)
json.dump(out, open(vpath("state/archive_check.json"), "w"), indent=1, default=str)
print("checked", len(out), "| hosts with confirmed planets:", sum(bool(o.get("archive")) for o in out),
      "| same-period matches:", sum(any(h["same_period"] for h in o.get("archive", [])) for o in out),
      "| errors:", sum("error" in o for o in out))
