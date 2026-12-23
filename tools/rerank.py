import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, sqlite3, numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from vic.targets import priority
c = sqlite3.connect(vpath("state/vic.db"))
rows = c.execute("SELECT tic, rad, tmag, nsec, teff, known_toi FROM targets").fetchall()
tic = np.array([r[0] for r in rows]); rad = np.array([r[1] if r[1] is not None else np.nan for r in rows], float)
tmag = np.array([r[2] for r in rows], float); nsec = np.array([r[3] for r in rows], float)
teff = np.array([r[4] if r[4] is not None else np.nan for r in rows], float)
pri = priority(rad, rad, tmag, nsec, teff, np.zeros(len(rows)))
pri[np.array([r[5] is not None for r in rows])] *= 2.5
pri[np.nan_to_num(rad) > 1.6] *= 0.3
c.executemany("UPDATE targets SET priority=? WHERE tic=?", list(zip(pri.tolist(), tic.tolist()))); c.commit()
for r in c.execute("select tic,round(priority,4),nsec,tmag,teff,round(rad,2),known_toi from targets order by priority desc limit 12"): print(r)
top = c.execute("select teff from targets order by priority desc limit 20000").fetchall()
print("M dwarfs in top 20k:", sum(1 for (t,) in top if t and t < 4000))
