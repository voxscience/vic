"""Debug one injection: tools\\debug_truth.py TIC  (development; VIC_DEV not needed, writes nothing)."""
import sys, pathlib, numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from vic.db import connect
from vic.fetch import plan, download_star
from vic.analyze import prepare, analyze, stellar
from vic.known import load as load_known
from vic import truth

tic = int(sys.argv[1])
c = connect()
r = c.execute("SELECT tic,priority,nsec,tmag,teff,rad,known_toi,ra,dec,sectors FROM targets WHERE tic=?", (tic,)).fetchone()
row = dict(zip(("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors"), r))
with ThreadPoolExecutor(12) as pool:
    lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
rad, rho, teff = stellar(lc["meta"], row)
kn = load_known().get(tic, [])
print("known:", [(k["toi"], k["period"]) for k in kn], "rad", rad, "rho", rho, "teff", teff, "npts", len(lc["t"]))
lci, p = truth.inject(lc, rad, teff, tic)
print("injected:", {k: round(v, 4) if isinstance(v, float) else v for k, v in p.items()})
print("min flux ratio:", float((lci["f"] / lc["f"]).min()), "n points depressed:", int((lci["f"] < lc["f"] * (1 - 1e-6)).sum()))
d = prepare(lci)
ph = ((d["t"] - (p["t0"] - 2457000)) / p["period"] + 0.5) % 1 - 0.5
intr = np.abs(ph) * p["period"] < p["dur_h"] / 48
print("after prepare: points", len(d["t"]), "in-transit", int(intr.sum()), "mean in-transit r (ppm)", float(d["r"][intr].mean() * 1e6), "sigma", float(np.median(d["sig"]) * 1e6))
res, sigs, _ = analyze(tic, d, lc["meta"], row, kn)
for s in sigs:
    print({k: (round(s[k], 4) if isinstance(s.get(k), float) else s.get(k)) for k in ("kind", "period", "t0", "snr", "sde", "depth_ppm", "verdict", "flags")})
print("match:", truth.match(p, sigs))
_, sigs0, _ = analyze(tic, prepare(lc), lc["meta"], row, kn)
print("without injection:", [(round(s["period"] or 0, 4), round(s["snr"], 1), s["verdict"]) for s in sigs0])
