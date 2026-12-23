"""Injection-recovery on real light curves (known planets masked first)."""
import sys, numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from concurrent.futures import ThreadPoolExecutor
from vic.fetch import products, download_star
from vic.analyze import prepare, analyze
from vic.vet import mask
cases = {261136679: (1.10, [(6.2678, 1519.8068, 3.0)]),                       # pi Men, mask c
         150428135: (0.42, [(16.0511, 1332.31, 3.0), (9.9773, 1331.36, 2.5), (37.4236, 1356.3, 3.5), (27.81, 2926.4, 3.0)]),
         98796344: (0.27, [])}
pl = products(list(cases))
rng = np.random.default_rng(7)
with ThreadPoolExecutor(12) as pool:
    for tic, (rs, known) in cases.items():
        lc = download_star(tic, pl[tic], pool); d = prepare(lc)
        for P, t0, dh in known:
            d = mask(d, P, t0, dh / 24, 2.5)
        res, sigs, _ = analyze(tic, d, lc["meta"], {"rad": rs}, [])
        print(f"TIC {tic} after masking: {[(round(s['period'] or 0, 3), round(s['snr'], 1), s['verdict']) for s in sigs]}", flush=True)
        for rp in (0.7, 1.0, 1.4, 2.0):
            hits = 0
            for k in range(4):
                P = rng.uniform(3, 30); ph0 = rng.uniform(0, P)
                rho = 1 / rs**2 if rs < 1.5 else 0.7
                D = 13 / 24 * (P / 365.25) ** (1 / 3) * rho ** (-1 / 3) * 0.85
                dep = (rp / 109.1 / rs) ** 2
                d2 = dict(d); x = ((d["t"] - ph0) / P + .5) % 1 - .5
                d2["r"] = d["r"] - dep * (np.abs(x * P) < D / 2)
                _, sg, _ = analyze(tic, d2, lc["meta"], {"rad": rs}, [])
                hits += any(s["kind"] == "periodic" and s["verdict"] == "CANDIDATE" and abs(s["period"] / P - 1) < 0.002 for s in sg)
            print(f"   Rp {rp} Re (depth {dep*1e6:.0f} ppm): recovered {hits}/4 as CANDIDATE", flush=True)
