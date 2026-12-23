"""Individual transit times for TIC 306363166 (TOI-4719.01) and a linear ephemeris fit."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import io, sys, json, sqlite3, requests, numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from concurrent.futures import ThreadPoolExecutor
from vic.fetch import plan, download_star
from vic.analyze import prepare
from vic.review import model
tic = 306363166; p = f"{tic:016d}"
c = sqlite3.connect(vpath("state/vic.db"))
f = json.loads(c.execute("select fit from reviews where tic=? and fit is not null order by score desc", (tic,)).fetchone()[0])
dep, T14, ff = f["depth_ppm"] / 1e6, f["duration_h"] / 24, f["flat_fraction"]
ra, dec, sec = c.execute("select ra,dec,sectors from targets where tic=?", (tic,)).fetchone()
with ThreadPoolExecutor(12) as pool:
    d = prepare(download_star(tic, plan(tic, ra, dec, sec), pool))
series = [("SPOC/TESS-SPOC", d["t"], d["r"], d["sig"])]
r = requests.get(f"https://archive.stsci.edu/hlsps/qlp/s0033/{p[0:4]}/{p[4:8]}/{p[8:12]}/{p[12:16]}/hlsp_qlp_tess_ffi_s0033-{p}_tess_v01_llc.fits", timeout=120)
h = fits.open(io.BytesIO(r.content)); q = h[1].data
t = np.asarray(q["TIME"], float); fl = np.asarray(q["KSPSAP_FLUX"], float); qq = np.asarray(q["QUALITY"], int)
ok = np.isfinite(t) & np.isfinite(fl) & (qq == 0); t, fl = t[ok], fl[ok] / np.median(fl[ok]) - 1
series.append(("QLP s33", t, fl, np.full(len(t), 1.4826 * np.median(np.abs(fl - np.median(fl))))))
guesses = [2216.16, 3684.45, 4271.80, 4301.17, 4330.54]
times = []
for g in guesses:
    for name, tt, rr, ss in series:
        m = np.abs(tt - g) < 0.5
        if m.sum() < 20: continue
        res = least_squares(lambda x: (rr[m] - (x[1] + model(tt[m], [1000.0, x[0], dep * x[2], T14, ff], exp=(30 if 'QLP' in name else 10) / 1440))) / ss[m],
                            [g, 0.0, 1.0])
        J = res.jac; cov = np.linalg.inv(J.T @ J) * max(np.sum(res.fun**2) / max(m.sum() - 3, 1), 1)
        times.append((res.x[0], float(np.sqrt(cov[0, 0])), name, res.x[2] * dep * 1e6))
        print(f"transit {res.x[0] + 2457000:.5f} +/- {np.sqrt(cov[0,0])*1440:.1f} min  depth {res.x[2]*dep*1e6:.0f} ppm  [{name}]")
T = np.array([x[0] for x in times]); E = np.array([x[1] for x in times])
n = np.round((T - T[-2]) / 29.3663)
A = np.vstack([np.ones_like(n), n]).T; W = np.diag(1 / E**2)
cov = np.linalg.inv(A.T @ W @ A); sol = cov @ A.T @ W @ T
resid = (T - A @ sol) * 1440
print(f"\nLinear ephemeris: T0 = {sol[0] + 2457000:.5f} +/- {np.sqrt(cov[0,0])*1440:.1f} min (BJD_TDB), P = {sol[1]:.6f} +/- {np.sqrt(cov[1,1]):.6f} d")
print("epochs:", n.astype(int).tolist(), " O-C (min):", np.round(resid, 1).tolist(), " chi2:", round(float(np.sum((resid / (E * 1440))**2)), 2))
json.dump(dict(T0_bjd=sol[0] + 2457000, T0_err_d=float(np.sqrt(cov[0, 0])), P=sol[1], P_err=float(np.sqrt(cov[1, 1])),
               transits=[dict(t_bjd=x[0] + 2457000, err_min=x[1] * 1440, source=x[2], depth_ppm=x[3]) for x in times],
               o_minus_c_min=resid.tolist()), open(vpath("state/toi4719_ephemeris.json"), "w"), indent=1)
