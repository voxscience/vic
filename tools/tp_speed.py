import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import time, sqlite3, numpy as np, tess_stars2px as tp
c = sqlite3.connect(vpath("state/vic.db"), timeout=60)
r = np.array(c.execute("select tic, ra, dec from targets where ra is not null limit 100000").fetchall())
t = time.time()
res = tp.tess_stars2px_function_entry(r[:, 0].astype(np.int64), r[:, 1], r[:, 2], trySector=60)
print("one sector, 100k stars:", round(time.time() - t, 1), "s; hits", int((res[3] > 0).sum()))
