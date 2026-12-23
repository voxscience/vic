"""Blind recovery of known planets (known-TOI masking off) + injection-recovery, using production code."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, time, sqlite3, numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from concurrent.futures import ThreadPoolExecutor
from vic.fetch import plan, download_star
from vic.analyze import prepare, analyze
from vic.vet import mask
db = sqlite3.connect(vpath("state/vic.db"))
STARS = {150428135: "TOI-700 (9.98, 16.05, 27.8, 37.4 d)", 307210830: "L 98-59 (2.25, 3.69, 7.45 d)",
         259377017: "TOI-270 (3.36, 5.66, 11.38 d)", 261136679: "pi Men c (6.27 d)"}
def get(tic, pool):
    ra, dec, sec, rad, teff = db.execute("select ra,dec,sectors,rad,teff from targets where tic=?", (tic,)).fetchone()
    lc = download_star(tic, plan(tic, ra, dec, sec), pool)
    return lc, dict(rad=rad, teff=teff)
rng = np.random.default_rng(11)
with ThreadPoolExecutor(12) as pool:
    for tic, name in STARS.items():
        lc, row = get(tic, pool); d = prepare(lc)
        res, sigs, _ = analyze(tic, d, lc["meta"], row, [])
        print(f"\n{name}: {lc['n2min']} 2-min + {lc['nffi']} FFI sectors, search {res['seconds']:.1f}s, cdpp {res['cdpp_ppm']:.0f} ppm", flush=True)
        for s in sigs:
            print(f"   {s['kind']:8s} P={s['period'] if s['period'] is None else round(s['period'],4)} depth={s['depth_ppm']:.0f} "
                  f"SNR={s['snr']:.1f} ntr={s['ntr']} {s['verdict']} [{s['flags']}]", flush=True)
    for tic, known in ((261136679, [(6.2678, 1519.8068, 3.0)]),
                       (150428135, [(16.0511, 1332.31, 3.0), (9.9773, 1331.36, 2.5), (37.4236, 1356.3, 3.5), (27.81, 2926.4, 3.0)])):
        lc, row = get(tic, pool); d = prepare(lc)
        for P, t0, dh in known:
            d = mask(d, P, t0, dh / 24, 2.5)
        rs = row["rad"]; rho = 1 / rs**2
        for rp in ((0.6, 0.8, 1.0, 1.3) if rs < 0.6 else (0.8, 1.2, 1.6, 2.2)):
            hits = 0
            for k in range(5):
                P = rng.uniform(3, 40); ph0 = rng.uniform(0, P) + d["t"].min()
                D = 13 / 24 * (P / 365.25) ** (1 / 3) * rho ** (-1 / 3) * 0.85
                dep = (rp / 109.1 / rs) ** 2
                d2 = dict(d); x = ((d["t"] - ph0) / P + .5) % 1 - .5
                d2["r"] = d["r"] - dep * (np.abs(x * P) < D / 2)
                _, sg, _ = analyze(tic, d2, lc["meta"], row, [])
                hits += any(s["kind"] == "periodic" and s["verdict"] == "CANDIDATE" and abs(s["period"] / P - 1) < 0.003 for s in sg)
            print(f"   TIC {tic} injected Rp {rp} Re (depth {dep*1e6:.0f} ppm): {hits}/5 recovered as CANDIDATE", flush=True)
