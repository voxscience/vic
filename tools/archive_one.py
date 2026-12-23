import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, json, math, sqlite3, requests
sid = int(sys.argv[1])
c = sqlite3.connect(vpath("state/vic.db"), timeout=60)
f = json.loads(c.execute("select fit from reviews where signal_id=?", (sid,)).fetchone()[0])
dr = 0.00278; dra = dr / max(math.cos(math.radians(f["dec"])), 0.01)
q = (f"select pl_name,pl_orbper,pl_rade from pscomppars where ra between {f['ra'] - dra} and {f['ra'] + dra} "
     f"and dec between {f['dec'] - dr} and {f['dec'] + dr}")
print(requests.get("https://exoplanetarchive.ipac.caltech.edu/TAP/sync", params=dict(query=q, format="csv"), timeout=180).text)
