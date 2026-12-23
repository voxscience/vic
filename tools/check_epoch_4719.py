import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, json, sqlite3, numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from concurrent.futures import ThreadPoolExecutor
from vic.fetch import plan, download_star
from vic.analyze import prepare
c = sqlite3.connect(vpath("state/vic.db"))
tic = 306363166
ra, dec, sec = c.execute("select ra,dec,sectors from targets where tic=?", (tic,)).fetchone()
f = json.loads(c.execute("select fit from reviews where tic=? and fit is not null order by score desc", (tic,)).fetchone()[0])
with ThreadPoolExecutor(12) as pool:
    lc = download_star(tic, plan(tic, ra, dec, sec), pool)
d = prepare(lc)
print("sectors in data:", sorted(set(lc["sector"].tolist())), "time range", d["t"].min(), d["t"].max())
P, t0 = f["period"], f["epoch_btjd"]
toi_t = 2459201.745874 - 2457000
for label, tc0, per in (("our ephemeris", t0, P), ("our phase 0.5", t0 + P / 2, P), ("TOI-4719 listed", toi_t, 14.3953055)):
    n = np.round((d["t"] - tc0) / per); dt = d["t"] - tc0 - n * per
    for e in np.unique(n[np.abs(dt) < 0.06]):
        m = (n == e) & (np.abs(dt) < 0.06); near = (n == e) & (np.abs(dt) > 0.15) & (np.abs(dt) < 0.4)
        if m.sum() > 3 and near.sum() > 5:
            print(f"{label}: t={tc0 + e*per + 2457000:.3f} sector {int(np.median(d['sector'][m]))} depth {(np.median(d['r'][near]) - np.median(d['r'][m]))*1e6:.0f} ppm (n={m.sum()})")
