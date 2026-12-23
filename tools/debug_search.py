"""Debug the periodogram on an injected copy: tools\\debug_search.py TIC (development; writes nothing)."""
import sys, pathlib, numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from vic.db import connect
from vic.fetch import plan, download_star
from vic.analyze import prepare, stellar
from vic.known import load as load_known
from vic.vet import mask
from vic.bls_gpu import search, sde
from vic.config import PMIN_D, PMAX_D, OVERSAMPLE
from vic import truth

tic = int(sys.argv[1])
c = connect()
r = c.execute("SELECT tic,priority,nsec,tmag,teff,rad,known_toi,ra,dec,sectors FROM targets WHERE tic=?", (tic,)).fetchone()
row = dict(zip(("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors"), r))
with ThreadPoolExecutor(12) as pool:
    lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
rad, rho, teff = stellar(lc["meta"], row)
lci, p = truth.inject(lc, rad, teff, tic)
d = prepare(lci)
for k in load_known().get(tic, []):
    try:
        P, ep, Dh = float(k["period"]), float(k["epoch"]) - 2457000.0, float(k["dur_h"])
        if not np.isfinite(Dh): Dh = 3.0
        if np.isfinite(P + ep) and P > 0: d = mask(d, P, ep, max(Dh, 1.0) / 24, f=2.0)
    except (TypeError, ValueError): pass
print("points after known mask", len(d["t"]), "baseline", d["t"].max() - d["t"].min(), "sectors", np.unique(d["sector"]))
w = 1 / d["sig"] ** 2; y = d["r"] - np.average(d["r"], weights=w)
out = search(d["t"], y, w, rho, PMIN_D, PMAX_D, OVERSAMPLE)
print("grid size", len(out["freq"]))
snr, sd = sde(out["power"])
per = 1 / out["freq"]
for i in np.argsort(-snr)[:8]:
    print(f"P={per[i]:.4f} snr={snr[i]:.2f} sde={sd[i]:.2f} power={out['power'][i]:.3g}")
j = np.argmin(np.abs(per - p["period"]))
print(f"at injected P={p['period']:.4f}: nearest grid P={per[j]:.4f} snr={snr[j]:.2f} sde={sd[j]:.2f}; neighbourhood max snr="
      f"{snr[max(0,j-50):j+50].max():.2f}")
print("power stats: median", np.median(out["power"]), "max", out["power"].max())
