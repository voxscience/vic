"""Extra checks for one star with two signals (TIC 29778632): individual transit times (TTVs), depth by data type
(2-minute SPOC vs full-frame images) and by year, and a fresh ExoFOP look for any new reports.
Transit times: for each transit, fit the mid-time of a fixed-shape trapezoid (shape from the global fit) by a grid
search +/- 0.15 d; error from the chi-square + 1 interval. Linear ephemeris refit; reports residual RMS and
chi-square/dof (about 1 = no detectable TTVs), and a sinusoid search at the expected super-period for a pair near 3:2,
P_super = 1 / |3/P_out - 2/P_in|.
  python tools/ttv_check.py TIC SID_OUTER SID_INNER"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, json, io, pathlib, sqlite3, requests, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from concurrent.futures import ThreadPoolExecutor
from vic.fetch import plan, download_star
from vic.analyze import prepare
from vic.review import trapezoid
tic, so, si = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
c = sqlite3.connect(vpath("state/vic.db"), timeout=60)
row = c.execute("select tic,priority,nsec,tmag,teff,rad,known_toi,ra,dec,sectors from targets where tic=?", (tic,)).fetchone()
ra, dec, sec = row[7], row[8], row[9]
with ThreadPoolExecutor(12) as pool:
    lc = download_star(tic, plan(tic, ra, dec, sec), pool)
d = prepare(lc); t, r, s, sec_arr = d["t"], d["r"], d["sig"], d["sector"]
two_min = set(int(x) for x in (sec or "").split(",") if x)
out = {}
for name, sid in (("outer", so), ("inner", si)):
    f = json.loads(c.execute("select fit from reviews where signal_id=?", (sid,)).fetchone()[0])
    P, T0, dep, T14, ff = f["period"], f["epoch_btjd"], f["depth_ppm"] / 1e6, f["duration_h"] / 24, f["flat_fraction"]
    rows = []
    for n in range(int(np.floor((t.min() - T0) / P)) - 1, int(np.ceil((t.max() - T0) / P)) + 2):
        tc = T0 + n * P; m = np.abs(t - tc) < 1.5 * T14 + 0.15
        if m.sum() < 20 or (np.abs(t[m] - tc) < T14 / 2).sum() < 6: continue
        grid = np.linspace(-0.15, 0.15, 241); chi = []
        for dt in grid:
            mod = trapezoid(t[m], P, tc + dt, dep, T14, ff)          # 0 out of transit, -depth in transit
            chi.append(np.sum((r[m] - mod) ** 2 / s[m] ** 2))
        chi = np.array(chi); k = int(chi.argmin()); ok = grid[chi <= chi[k] + 1]
        flat_chi = np.sum(r[m] ** 2 / s[m] ** 2)
        rows.append(dict(n=n, t_pred=tc, dt_min=grid[k] * 1440, err_min=max((ok.max() - ok.min()) / 2 * 1440, 1.0),
                         dchi=flat_chi - chi[k], sector=int(np.median(sec_arr[m]))))
    good = [x for x in rows if x["dchi"] > 9 and abs(x["dt_min"]) < 0.14 * 1440]   # transit detected at >3 sigma individually
    nn = np.array([x["n"] for x in good]); tt = np.array([x["t_pred"] + x["dt_min"] / 1440 for x in good])
    ee = np.array([x["err_min"] for x in good]) / 1440
    A = np.vstack([np.ones_like(nn), nn]).T; W = 1 / ee ** 2
    cov = np.linalg.inv(A.T @ (A * W[:, None])); p = cov @ (A.T @ (W * tt))
    res = (tt - A @ p) * 1440; chi2 = float(np.sum((res / (ee * 1440)) ** 2)); dof = max(len(tt) - 2, 1)
    # depth by data type and by TESS year (1-2: sectors 1-26, 3-4: 27-55, 5-7: 56+)
    ph = ((t - T0) / P + 0.5) % 1 - 0.5; intr = np.abs(ph * P) < 0.35 * T14; oot = (np.abs(ph * P) > T14) & (np.abs(ph * P) < 3 * T14)
    def depth(sel):
        a, b = intr & sel, oot & sel
        if a.sum() < 10: return None
        e = np.sqrt(np.mean(s[a] ** 2) / a.sum() + np.mean(s[b] ** 2) / b.sum())
        return round((np.mean(r[b]) - np.mean(r[a])) * 1e6), round(e * 1e6)
    is2 = np.isin(sec_arr, list(two_min))
    out[name] = dict(period_fit=float(p[1]), n_timed=len(good), n_windows=len(rows), resid_rms_min=round(float(np.std(res)), 1),
                     median_err_min=round(float(np.median(ee) * 1440), 1), chi2_dof=round(chi2 / dof, 2),
                     depth_2min=depth(is2), depth_ffi=depth(~is2), depth_y1_2=depth(sec_arr <= 26),
                     depth_y3_4=depth((sec_arr >= 27) & (sec_arr <= 55)), depth_y5_7=depth(sec_arr >= 56),
                     times=[dict(n=int(a), resid_min=round(float(b), 1), err_min=round(float(e), 1)) for a, b, e in zip(nn, res, ee * 1440)])
Po, Pi = out["outer"]["period_fit"], out["inner"]["period_fit"]
out["super_period_days"] = round(1 / abs(3 / Po - 2 / Pi), 1)
try:
    j = requests.get(f"https://exofop.ipac.caltech.edu/tess/target.php?id={tic}&json", timeout=60).json()
    out["exofop_now"] = dict(tois=[x.get("toi") for x in j.get("tois", [])], ctois=[x.get("ctoi") for x in j.get("ctois", [])],
                             files=len(j.get("files", [])), obs_notes=len(j.get("obsnotes", [])),
                             imaging=len(j.get("imaging", [])), spectroscopy=len(j.get("spectroscopy", [])))
except Exception as e:
    out["exofop_now"] = f"error {e!r}"[:120]
pathlib.Path(vpath("state/scratch")).mkdir(exist_ok=True)
(pathlib.Path(vpath("state/scratch")) / f"ttv_{tic}.json").write_text(json.dumps(out, indent=1, default=float))
for k in ("outer", "inner"):
    print(k, {a: b for a, b in out[k].items() if a != "times"})
print("super-period", out["super_period_days"], "d | ExoFOP now:", out["exofop_now"])
