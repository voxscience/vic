"""Trust test C1: physical transit fit (vic/physfit.py) for one signal, on the native 2-minute points (2026-12-23: in
10-minute bins the ingress of small planets is not resolved and b is unidentifiable; at 2 min the injected b and density are
recovered). The trend is re-fitted without the transit points (prep.redetrend) so it cannot absorb part of the transit; only points
within 3 transit durations of a transit are fitted.
Catalogue density from TIC/Gaia radius and Teff via analyze.stellar (main-sequence mass). Never on the live root.
  VIC_ROOT=<trial root> python tools/c1_fit.py TIC PERIOD_D EPOCH_BJD DUR_H DEPTH_PPM [OUT.json]"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys, json, sqlite3
from concurrent.futures import ThreadPoolExecutor


def main():
    from vic.config import ROOT
    from vic.fetch import plan, download_star
    from vic.analyze import prepare, stellar
    from vic import campaign, physfit
    assert "/var/lib/vic" not in str(ROOT)
    tic, P, E, dur_h, dep = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    row = dict(zip(campaign.COLS, live.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (tic,)).fetchone()))
    with ThreadPoolExecutor(12) as pool: lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
    from vic.prep import redetrend, native
    import numpy as np
    d = prepare(lc, row); rad, rho, teff = stellar(lc["meta"], row)
    t0 = E - 2457000.0 if E > 2400000 else E; D = dur_h / 24
    n = native(lc, redetrend(d, P, t0, D))
    m = np.abs((((n["t"] - t0) / P + 0.5) % 1 - 0.5) * P) < 3 * D
    o = physfit.fit(n["t"][m], n["r"][m], n["sig"][m], P, t0, D, dep / 1e6, teff=teff, exp_min=2.0,
                    rho_cat=1.41 * rho if rho else None)                       # stellar(): solar units; 1 rho_sun = 1.41 g/cm3
    o.update(cadence="native 2 min", n_points=int(m.sum()))
    o.update(tic=tic, period=P, catalogue=dict(rstar_rsun=rad, rho_sun=rho, teff=teff))
    s = json.dumps(o, indent=1, default=float); print(s)
    if len(sys.argv) > 6: open(sys.argv[6], "w").write(s)


if __name__ == "__main__":
    main()
