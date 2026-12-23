"""Queue coverage by number of sectors and TOI-host status."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sqlite3, numpy as np, pathlib
c = sqlite3.connect(pathlib.Path(vpath("state")) / "vic.db", timeout=60)
r = np.array(c.execute("select coalesce(nsec,0), priority, status='DONE', (known_toi is not null and known_toi<>'') from targets").fetchall(), dtype=float)
print("stars", len(r), "done", int(r[:, 2].sum()))
for k in (1, 5, 10, 20, 30):
    m = r[:, 0] >= k
    print(f"nsec>={k}: {int(m.sum())} stars, done {int((m & (r[:, 2] == 1)).sum())}")
m = r[:, 3] == 1
print(f"TOI hosts: {int(m.sum())}, done {int((m & (r[:, 2] == 1)).sum())}")
q = r[r[:, 2] == 0]
print("median nsec of next 20000 queued (by priority):", np.median(q[np.argsort(-q[:, 1])][:20000, 0]))
