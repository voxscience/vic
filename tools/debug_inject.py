import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, sqlite3, numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from concurrent.futures import ThreadPoolExecutor
from vic.fetch import plan, download_star
from vic.analyze import prepare, analyze
from vic.vet import mask
db = sqlite3.connect(vpath("state/vic.db"))
tic = 261136679
ra, dec, sec, rad, teff = db.execute("select ra,dec,sectors,rad,teff from targets where tic=?", (tic,)).fetchone()
with ThreadPoolExecutor(12) as pool:
    lc = download_star(tic, plan(tic, ra, dec, sec), pool)
d = mask(prepare(lc), 6.2678, 1519.8068, 3.0 / 24, 2.5)
rng = np.random.default_rng(5)
rho = 1 / rad**2
for k in range(6):
    P = rng.uniform(3, 40); ph0 = rng.uniform(0, P) + d["t"].min()
    D = 13 / 24 * (P / 365.25) ** (1 / 3) * rho ** (-1 / 3) * 0.85
    dep = (2.2 / 109.1 / rad) ** 2
    d2 = dict(d); x = ((d["t"] - ph0) / P + .5) % 1 - .5
    d2["r"] = d["r"] - dep * (np.abs(x * P) < D / 2)
    _, sg, _ = analyze(tic, d2, lc["meta"], dict(rad=rad, teff=teff), [])
    print(f"inj P={P:.4f} D={D*24:.2f}h dep={dep*1e6:.0f}", flush=True)
    for s in sg[:3]:
        print(f"    P={s['period']} snr={s['snr']:.1f} sde={s['sde']} ntr={s['ntr']} dr={s['dur_ratio']} {s['verdict']} [{s['flags']}]", flush=True)
