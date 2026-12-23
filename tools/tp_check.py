"""Validate vic.rank.ffi_sectors_geom against tess-point for a random sample of stars and sectors."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, time, sqlite3, pathlib, numpy as np, tess_stars2px as tp
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from vic.rank import ffi_sectors_geom
c = sqlite3.connect(vpath("state/vic.db"), timeout=60)
r = np.array(c.execute("select tic, ra, dec from targets where ra is not null order by random() limit 3000").fetchall())
secs = list(range(1, 110))
t = time.time(); res = tp.tess_stars2px_function_entry(r[:, 0].astype(np.int64), r[:, 1], r[:, 2]); tt = time.time() - t
truth = np.zeros((len(r), len(secs)), bool)
pos = {int(x): i for i, x in enumerate(r[:, 0].astype(np.int64))}
for tid, s in zip(res[0], res[3]):
    if 1 <= s <= 109: truth[pos[int(tid)], s - 1] = True
for hd in (11.4, 11.6, 11.8, 12.0):
    g = ffi_sectors_geom(r[:, 1], r[:, 2], secs, half_deg=hd)
    print(f"half {hd}: extra {(g & ~truth).sum()}, missed {(~g & truth).sum()}, count diff 95pct {np.percentile(np.abs(g.sum(1)-truth.sum(1)),95)}, max {np.abs(g.sum(1)-truth.sum(1)).max()}")
t = time.time(); g = ffi_sectors_geom(r[:, 1], r[:, 2], secs); tg = time.time() - t
pos = {int(x): i for i, x in enumerate(r[:, 0].astype(np.int64))}
for tid, s in zip(res[0], res[3]):
    if 1 <= s <= 109: truth[pos[int(tid)], s - 1] = True
agree = (g == truth).mean(); fp = (g & ~truth).sum(); fn = (~g & truth).sum()
cnt_g = g.sum(1); cnt_t = truth.sum(1)
print(f"geom {tg:.2f}s vs tess-point {tt:.1f}s; cell agreement {agree:.4f}; extra {fp}, missed {fn} of {truth.sum()} star-sectors")
print(f"per-star sector count: median abs diff {np.median(np.abs(cnt_g - cnt_t))}, 95th pct {np.percentile(np.abs(cnt_g - cnt_t), 95)}, max {np.abs(cnt_g - cnt_t).max()}")
