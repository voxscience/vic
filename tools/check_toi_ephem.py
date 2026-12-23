"""Does a listed TOI ephemeris actually fit the TESS data, compared with Vic's?"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, json, sqlite3, numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from concurrent.futures import ThreadPoolExecutor
from vic.fetch import plan, download_star
from vic.analyze import prepare
from vic.vet import box_fit
c = sqlite3.connect(vpath("state/vic.db"))
cases = {306363166: [("TOI-4719.01 listed", 14.3953055, 2459201.745874, 2.87)],
         270494650: [("TOI-7357.01 listed", 60.3541599, 2460516.135267, 6.682)]}
with ThreadPoolExecutor(12) as pool:
    for tic, eph in cases.items():
        ra, dec, sec = c.execute("select ra,dec,sectors from targets where tic=?", (tic,)).fetchone()
        f = json.loads(c.execute("select fit from reviews where tic=? and fit is not null order by score desc", (tic,)).fetchone()[0])
        d = prepare(download_star(tic, plan(tic, ra, dec, sec), pool)); w = 1 / d["sig"] ** 2
        eph = eph + [("Vic", f["period"], f["epoch_bjd"], f["duration_h"])]
        for name, P, ep, dh in eph:
            b = box_fit(d["t"], d["r"], w, P, ep - 2457000, dh / 24)
            ph = (((d["t"] - (ep - 2457000)) / P + 0.5) % 1 - 0.5) * P
            ntr = len(np.unique(np.round((d["t"][np.abs(ph) < dh / 48] - (ep - 2457000)) / P)))
            print(f"TIC {tic} {name}: P={P} -> depth {b['depth']*1e6:.0f} ppm, SNR {b['depth']/b['err']:.1f}, transits covered {ntr}", flush=True)
