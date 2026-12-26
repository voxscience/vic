"""Second-pass review of CANDIDATE signals and submission-ready packages.

For each candidate: re-download the light curve, fit a transit (trapezoid) model with uncertainties,
check that every sector shows the same depth, check every Gaia DR3 neighbour that could be the true
source of the dip, compare the transit shape with the star's density, and cross-check known objects again.
Survivors get a package folder with parameters in ExoFOP's candidate fields, a report, plots and provenance.
Nothing is uploaded anywhere."""
import io, json, time, hashlib, warnings, traceback, numpy as np, pandas as pd, requests
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from scipy.optimize import least_squares
from scipy.stats import chi2 as chi2dist
from .config import ROOT, CODE, CAND
from .db import connect, now
from .fetch import plan, download_star
from .analyze import prepare, stellar
from .vet import mask
from .known import load as load_known
from .ops.store import NetworkError
from . import gaia_dr4
# Gaia is not on the critical path (decision 0050): a lookup that does not answer quickly leaves the review
# complete with the catalogue values and marks it "Gaia pending"; recheck_pending() redoes it when Gaia answers again.
GAIA_QUICK = dict(tries=2, timeout=60)

warnings.filterwarnings("ignore")
PKG = CAND / "packages"
SCHEMA = """CREATE TABLE IF NOT EXISTS reviews(signal_id INTEGER PRIMARY KEY, tic INTEGER, status TEXT, score REAL,
            reasons TEXT, fit TEXT, package TEXT, utc TEXT)"""

# ---------- transit model ----------
def trapezoid(t, P, t0, depth, T14, f):
    """Trapezoid transit: total duration T14 (days), flat-bottom fraction f (0..1)."""
    x = np.abs(((t - t0) / P + 0.5) % 1 - 0.5) * P
    T23 = f * T14; ing = max((T14 - T23) / 2, 1e-5)
    m = np.zeros_like(t)
    m[x <= T23 / 2] = -depth
    s = (x > T23 / 2) & (x < T14 / 2)
    m[s] = -depth * (T14 / 2 - x[s]) / ing
    return m

def model(t, p, exp=10 / 1440):
    # average over the 10-minute bin
    off = exp * (np.arange(5) - 2) / 5
    return np.mean([trapezoid(t + o, *p) for o in off], axis=0)

def fit_transit(t, r, sig, P, t0, D, depth):
    p0 = [P, t0, max(depth, 1e-5), D, 0.5]
    lo = [P * (1 - 2e-3), t0 - D / 2, 0, D * 0.3, 0.0]
    hi = [P * (1 + 2e-3), t0 + D / 2, 0.5, D * 2.5, 0.98]
    near = np.abs(((t - t0) / P + 0.5) % 1 - 0.5) * P < 3 * D       # fit only around transits
    tt, rr, ss = t[near], r[near], sig[near]
    res = least_squares(lambda p: (rr - model(tt, p)) / ss, p0, bounds=(lo, hi), x_scale=[P * 1e-4, D / 10, depth / 5 + 1e-6, D / 10, 0.1])
    J = res.jac; dof = max(len(rr) - 5, 1)
    red = float(np.sum(res.fun ** 2) / dof)
    try:
        cov = np.linalg.inv(J.T @ J) * max(red, 1.0)
        err = np.sqrt(np.clip(np.diag(cov), 0, None))
    except np.linalg.LinAlgError:
        err = np.full(5, np.nan)
    return res.x, err, red, res.success

def sector_depths(d, P, t0, depth, T14, f):
    out = []
    shape = model(d["t"], [P, t0, 1.0, T14, f])
    for s in np.unique(d["sector"]):
        m = (d["sector"] == s) & (shape < -0.05)
        if m.sum() < 3: continue
        mm = d["sector"] == s
        w = 1 / d["sig"][mm] ** 2; h = -shape[mm]
        a = np.sum(w * h * h)
        if a <= 0: continue
        dep = np.sum(w * h * (-d["r"][mm])) / a
        out.append((int(s), float(dep), float(1 / np.sqrt(a))))
    if len(out) < 2:
        return out, 1.0
    dep = np.array([o[1] for o in out]); err = np.array([o[2] for o in out])
    mean = np.sum(dep / err**2) / np.sum(1 / err**2)
    err = np.hypot(err, 0.05 * abs(mean))   # allow 5% sector-to-sector calibration differences (crowding, apertures)
    c2 = np.sum(((dep - mean) / err) ** 2)
    return out, float(chi2dist.sf(c2, len(out) - 1))

# ---------- Gaia neighbours ----------
def gaia_neighbours(ra, dec, radius_arcsec=126):
    q = (f"SELECT source_id,ra,dec,phot_g_mean_mag FROM gaiadr3.gaia_source WHERE "
         f"1=CONTAINS(POINT(ra,dec),CIRCLE({ra},{dec},{radius_arcsec/3600}))")
    try: text = gaia_dr4.query_csv(q, **GAIA_QUICK)            # cached answer of the fixed DR3 release (decision 0056)
    except Exception: return None
    g = pd.read_csv(io.StringIO(text))
    g["sep"] = 3600 * np.hypot((g.ra - ra) * np.cos(np.radians(dec)), g.dec - dec)
    return g.dropna(subset=["phot_g_mean_mag"]).sort_values("sep")

def gaia_star_params(ra, dec, tmag):
    """Stellar radius / Teff / mass for the target from Gaia DR3 astrophysical parameters, used when the TIC row has
    none (2026-12-14: TIC 29778632 had no TIC radius and silently got 1 Rsun). Target = the source within 10 arcsec
    whose G is closest to Tmag + 0.4. Returns dict(rad, teff, mass, source) or None; raises NetworkError if Gaia does not answer."""
    q = ("SELECT g.source_id, g.phot_g_mean_mag, ap.radius_flame, ap.radius_gspphot, ap.teff_gspphot, ap.mass_flame "
         "FROM gaiadr3.gaia_source AS g LEFT OUTER JOIN gaiadr3.astrophysical_parameters AS ap ON ap.source_id = g.source_id "
         f"WHERE 1=CONTAINS(POINT(g.ra, g.dec), CIRCLE({ra}, {dec}, {10/3600}))")
    for attempt in range(1):
        try:
            text = gaia_dr4.query_csv(q, **GAIA_QUICK)              # cached answer of the fixed DR3 release (decision 0056)
            # source_id as int64 and read by column: a whole-row Series is cast to float and garbles 19-digit IDs
            g = pd.read_csv(io.StringIO(text), dtype={"source_id": "int64"}).dropna(subset=["phot_g_mean_mag"])
            if not len(g): return None
            i = int((g.phot_g_mean_mag - ((tmag or 12) + 0.4)).abs().values.argmin())
            for col, label in (("radius_flame", "Gaia DR3 FLAME"), ("radius_gspphot", "Gaia DR3 GSP-Phot")):
                v = g[col].values[i]
                if pd.notna(v) and v > 0:
                    tv, mv = g["teff_gspphot"].values[i], g["mass_flame"].values[i]
                    return dict(rad=float(v), teff=float(tv) if pd.notna(tv) else None,
                                mass=float(mv) if pd.notna(mv) else None,
                                source=f"{label} (source_id {int(g['source_id'].values[i])})")
            return None
        except Exception: pass
    raise NetworkError("Gaia DR3 radius query failed")

def blend_check(g, tmag, depth):
    """Which neighbours are bright enough that an eclipse on them could produce the observed dip?"""
    if g is None or len(g) == 0:
        return None, [], "Gaia query failed"
    cand = g[g.sep < 10]
    tgt = cand.iloc[(cand.phot_g_mean_mag - (tmag + 0.4)).abs().argsort()[:1]] if len(cand) else g.iloc[:1]
    G0 = float(tgt.phot_g_mean_mag.iloc[0]); sid = int(tgt.source_id.iloc[0])
    rows = []
    for r in g[g.source_id != sid].itertuples():
        if r.sep > 105: continue                                   # beyond ~5 TESS pixels: negligible in aperture
        frac = 10 ** (-0.4 * (r.phot_g_mean_mag - G0))              # flux relative to target
        psf = np.exp(-0.5 * (r.sep / 21.0 / 1.2) ** 2)              # rough share of its light in the target aperture
        needed = depth * (1 + frac * psf) / max(frac * psf, 1e-12)  # eclipse depth the neighbour would need
        if needed <= 0.5:
            rows.append(dict(source_id=int(r.source_id), sep_arcsec=round(r.sep, 1), dG=round(r.phot_g_mean_mag - G0, 2),
                             needed_depth=round(needed, 3)))
    return sid, rows, None

Q_MAX = 0.30        # decision 0038

def too_long(dur_h, P):
    """Reason why the dip found by the search is too long for an orbit of P days, or None."""
    if dur_h / 24 / P > Q_MAX: return f"dip lasts {dur_h / 24 / P:.0%} of the orbit"

# ---------- review one ----------
def review_signal(c, sig_row, pool, known):
    sid, tic, P, t0bjd, dur_h, depth_ppm, snr = sig_row
    ra, dec, sectors, rad, teff, tmag, ktoi = c.execute(
        "select ra,dec,sectors,rad,teff,tmag,known_toi from targets where tic=?", (tic,)).fetchone()
    reasons = []
    # 1. duplicates / known objects (ExoFOP rule: same period or integer multiple -> not new)
    from .known import alias
    for k in known.get(tic, []):
        a = alias(P, k["period"], tol=0.003)
        if a is not None:
            reasons.append(f"matches known {k['toi']}" + (f" ({a})" if a else ""))
    # 2. light curve, with other signals on this star masked
    plist = plan(tic, ra, dec, sectors)
    lc = download_star(tic, plist, pool)
    d = prepare(lc)
    for k in known.get(tic, []):
        try:
            kp, ke, kd = float(k["period"]), float(k["epoch"]) - 2457000, float(k["dur_h"]) if np.isfinite(float(k["dur_h"])) else 3.0
            if np.isfinite(kp + ke) and kp > 0: d = mask(d, kp, ke, kd / 24, 2.0)
        except (TypeError, ValueError):
            pass
    for (oP, ot0, od) in c.execute("select period,t0,dur_h from signals where tic=? and kind='periodic' and id<>? and verdict IS NOT 'SUPERSEDED'", (tic, sid)).fetchall():
        if oP and abs(oP / P - 1) > 0.003:
            d = mask(d, oP, ot0 - 2457000, od / 24, 1.5)
    t0 = t0bjd - 2457000
    p, e, red, ok = fit_transit(d["t"], d["r"], d["sig"], P, t0, dur_h / 24, depth_ppm / 1e6)
    from .config import SWITCHES
    if SWITCHES.get("review_redetrend") and ok:       # decision 0033: the running median follows long transits; take it again without them
        from .prep import redetrend
        d = redetrend(d, p[0], p[1], p[3]); p, e, red, ok = fit_transit(d["t"], d["r"], d["sig"], p[0], p[1], p[3], p[2])
    Pf, t0f, depf, T14, ff = p
    dep_snr = depf / e[2] if e[2] > 0 else 0
    if not ok: reasons.append("transit fit did not converge")
    if dep_snr < 7: reasons.append(f"fitted depth only {dep_snr:.1f} sigma")
    # 3. per-sector consistency (blends with a neighbour change depth with each sector's aperture)
    secs, p_sec = sector_depths(d, Pf, t0f, depf, T14, ff)
    # Benchmark (tools/review_bench.py, 168 known TOIs): p<1e-3 rejected real planets observed with mixed
    # 2-min/FFI apertures; p<1e-6 keeps the blend signature while passing 95% of known objects.
    if p_sec < 1e-6: reasons.append(f"depth differs between sectors (p={p_sec:.1e})")
    # 4. star density from the transit shape vs catalogue star
    rstar_source = "TIC"; gaia_pending = []
    if not (rad and np.isfinite(float(rad)) and float(rad) > 0.08):
        try: gp = gaia_star_params(ra, dec, tmag)
        except NetworkError: gp = None; gaia_pending.append("Gaia DR3 radius")
        if gp:
            rad, rstar_source = gp["rad"], gp["source"]
            if not (teff and np.isfinite(float(teff))) and gp["teff"]: teff = gp["teff"]
        else:
            rstar_source = "assumed 1 Rsun (no TIC or Gaia radius)"   # S4 counts as not measured (decision 0010)
    if SWITCHES.get("dr4_radius") or SWITCHES.get("dr4_binary"):      # no answer: review completes, marked pending (0050)
        from . import gaia_dr4
        try: dr4 = gaia_dr4.target(ra, dec, tmag, **GAIA_QUICK)
        except NetworkError: dr4 = None; gaia_pending.append("Gaia DR4")
        r4 = gaia_dr4.radius(dr4) if dr4 else None; bin4 = gaia_dr4.verdict(dr4, Pf) if dr4 else None
        if SWITCHES.get("dr4_radius") and r4: rad, rstar_source = r4[0], r4[2]; teff = r4[1] or teff
        if SWITCHES.get("dr4_binary") and bin4 and bin4.startswith("star at"): reasons.append(f"Gaia DR4: {bin4}, an eclipsing binary (velocity orbit)")
    Rs, rho_cat, _ = stellar({}, dict(rad=rad, teff=teff))
    k = np.sqrt(max(depf, 1e-9)); T23 = ff * T14
    try:
        b2 = ((1 - k) ** 2 - (T23 / T14) ** 2 * (1 + k) ** 2) / (1 - (T23 / T14) ** 2)
        aR = np.sqrt(((1 + k) ** 2 - max(b2, 0) * (1 - (np.sin(T14 * np.pi / Pf)) ** 2)) / np.sin(T14 * np.pi / Pf) ** 2)
        rho_tr = 3 * np.pi / (6.674e-8 * (Pf * 86400) ** 2) * aR ** 3 / 1.41
    except Exception:
        rho_tr = np.nan
    rho_ratio = rho_tr / rho_cat if np.isfinite(rho_tr) and rho_cat > 0 else np.nan
    # The impact parameter b is not measurable for shallow, noisy transits (the fitted ingress is always too long,
    # implying b ~ 1 and a density 10-30x too low). Use only the robust bound: with b = 0 the transit-implied
    # density is at its MAXIMUM; if even that is far below the catalogue density, the transit is too long for
    # this star (light from a bigger star / blend). Benchmark: old rule rejected 12% of known TOIs, this one 1%.
    sinT = np.sin(np.pi * T14 / Pf)
    rho_max = 3 * np.pi / (6.674e-8 * (Pf * 86400) ** 2) * ((1 + k) / sinT) ** 3 / 1.41 if sinT > 0 else np.nan
    rho_max_ratio = rho_max / rho_cat if np.isfinite(rho_max) and rho_cat > 0 else np.nan
    if np.isfinite(rho_max_ratio) and rho_max_ratio < 1 / 6:
        reasons.append(f"transit too long for this star even for a central transit (max density x{rho_max_ratio:.2g} the catalogue value)")
    if SWITCHES.get("duration_cut") and too_long(dur_h, P): reasons.append(too_long(dur_h, P))      # decision 0038: pulsating stars pass the limit above when the star is large
    rp = k * Rs * 109.1
    if rp > 22: reasons.append(f"radius {rp:.1f} Re: likely eclipsing binary")
    if ff < 0.1 and k > 0.12: reasons.append("V-shaped and deep: likely grazing eclipsing binary")
    # 5. Gaia neighbours
    g = gaia_neighbours(ra, dec)
    if g is None: gaia_pending.append("Gaia DR3 neighbours")
    gsid, blends, gerr = blend_check(g, tmag or 12, depf)
    # A neighbour that COULD cause the dip is almost always present (75% of known TOIs in the benchmark), so it is
    # recorded as a warning, not a rejection. Whether it DOES is decided later by evidence: difference imaging and
    # centroids (deep.py, offset > 3 sigma -> demoted) and TRICERATOPS NFPP < 0.001, which models every Gaia neighbour.
    warnings_ = []
    if gerr: warnings_.append(gerr)
    if gaia_pending: warnings_.append(f"Gaia did not answer ({', '.join(gaia_pending)}): reviewed with catalogue values, rechecked automatically")
    if blends: warnings_.append(f"{len(blends)} Gaia neighbour(s) within 105\" bright enough to cause the dip (tested later by difference imaging and TRICERATOPS)")
    # 5b. instrument-glitch overlap (council improvement 3): always measured; rejects only when the switch is on.
    from .config import SETTINGS
    from . import glitch
    lc_secs = sorted(int(s) for s in np.unique(lc["sector"]))
    try:
        gfrac = glitch.fraction(ra, dec, Pf, t0f + 2457000, T14 * 24, lc_secs)
    except Exception:
        gfrac = None
    if SWITCHES.get("glitch_veto") and gfrac is not None and gfrac >= SETTINGS["glitch_veto"]["min_fraction"]:
        reasons.append(f"{gfrac:.0%} of transits coincide with instrument-wide events (glitch map)")
    # 6. same object as a known one? (transits line up with a catalogued epoch; its period may be wrong or unknown)
    same = []
    for kk in known.get(tic, []):
        try: ke = float(kk["epoch"])
        except (TypeError, ValueError): continue
        if not np.isfinite(ke): continue
        n = (ke - (t0f + 2457000)) / Pf
        off_h = abs(n - round(n)) * Pf * 24
        try: kp = float(kk["period"])
        except (TypeError, ValueError): kp = np.nan
        ratio_ok = (not np.isfinite(kp)) or alias(Pf, kp, tol=0.01, nmax=200) is not None
        if off_h < max(1.0, T14 * 24 / 2) and ratio_ok:
            same.append(f"{kk['toi']} (listed P={kp if np.isfinite(kp) else 'unknown'})")
    status = "SHORTLIST" if not reasons else "REJECTED"
    if same and not any("matches known" in r for r in reasons):
        label = "; ".join(same)
        if "false positive" in label:
            status = "REJECTED"; reasons.append(f"same object as {label}")
        elif status == "SHORTLIST":
            status = "UPDATE"; reasons.append(f"same object as {label}: Vic period {Pf:.5f} d")
    score = float(dep_snr) * (0.5 if blends else 1.0)
    if status == "SHORTLIST" and dep_snr > 30 and rp > 8:
        # The official pipelines would almost surely have seen a signal this strong; if it never became a TOI,
        # the TESS team most likely already judged it an eclipsing binary.
        status = "CAUTION"; score *= 0.2
        reasons.append("very strong giant-size signal that never became a TOI: probably already judged an eclipsing binary")
    fit = dict(period=Pf, period_err=e[0], epoch_btjd=t0f, epoch_bjd=t0f + 2457000, epoch_err=e[1],
               depth_ppm=depf * 1e6, depth_err_ppm=e[2] * 1e6, duration_h=T14 * 24, duration_err_h=e[3] * 24,
               flat_fraction=ff, rp_rs=k, rp_re=rp, rstar=Rs, rstar_source=rstar_source, teff=teff, tmag=tmag,
               red_chi2=red, depth_snr=dep_snr,
               sector_depths=secs, sector_consistency_p=p_sec, rho_ratio=rho_ratio, rho_max_ratio=rho_max_ratio,
               warnings=warnings_, glitch_fraction=gfrac, gaia_source=gsid, gaia_blends=blends,
               n2min=lc["n2min"], nffi=lc["nffi"], sectors=sorted(int(s) for s in np.unique(lc["sector"])),
               urls=[(u if u.startswith("http") else "https://mast.stsci.edu/api/v0.1/Download/file?uri=" + u)
                     for s, _, u in plist if s in set(int(x) for x in np.unique(lc["sector"]))],
               ra=ra, dec=dec, known_on_star=ktoi, gaia_pending=gaia_pending)
    return status, score, reasons, fit, d

# ---------- package ----------
def code_version():
    h = hashlib.sha256()
    for f in sorted((CODE / "vic").glob("*.py")):
        h.update(f.read_bytes())
    return h.hexdigest()[:16]

def plots(folder, tic, d, fit):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    P, t0, T14 = fit["period"], fit["epoch_btjd"], fit["duration_h"] / 24
    p = [P, t0, fit["depth_ppm"] / 1e6, T14, fit["flat_fraction"]]
    t, r = d["t"], d["r"] * 1e6
    x = (((t - t0) / P + 0.5) % 1 - 0.5) * P * 24
    m = np.abs(x) < 3 * fit["duration_h"]
    ep = np.round((t - t0) / P).astype(int)
    fig, ax = plt.subplots(2, 2, figsize=(12, 8), dpi=90)
    ax[0, 0].plot(t, r, ",", color="0.4"); ax[0, 0].set_title(f"TIC {tic} detrended light curve, sectors {fit['sectors']}", fontsize=8)
    ax[0, 0].set_xlabel("BJD - 2457000"); ax[0, 0].set_ylabel("ppm")
    xs = np.linspace(-3 * fit["duration_h"], 3 * fit["duration_h"], 400)
    ax[0, 1].plot(x[m], r[m], ".", ms=2, color="0.6")
    bins = np.linspace(xs[0], xs[-1], 41); idx = np.digitize(x[m], bins)
    ax[0, 1].plot((bins[1:] + bins[:-1]) / 2, [np.mean(r[m][idx == i]) if (idx == i).sum() else np.nan for i in range(1, 41)], "ko", ms=4)
    ax[0, 1].plot(xs, model(t0 + xs / 24, p) * 1e6, "r-")
    ax[0, 1].set_title(f"P={P:.5f}+/-{fit['period_err']:.5f} d, depth {fit['depth_ppm']:.0f}+/-{fit['depth_err_ppm']:.0f} ppm, "
                       f"T14 {fit['duration_h']:.2f} h, Rp {fit['rp_re']:.2f} Re", fontsize=8)
    ax[0, 1].set_xlabel("hours from mid-transit")
    for k, col in ((0, "tab:blue"), (1, "tab:orange")):
        mm = m & (ep % 2 == k); idx = np.digitize(x[mm], bins)
        ax[1, 0].plot((bins[1:] + bins[:-1]) / 2, [np.mean(r[mm][idx == i]) if (idx == i).sum() else np.nan for i in range(1, 41)],
                      "o-", color=col, ms=3, label="even" if k == 0 else "odd")
    ax[1, 0].legend(); ax[1, 0].set_title("odd vs even transits", fontsize=8); ax[1, 0].set_xlabel("hours from mid-transit")
    ph = ((t - t0) / P) % 1
    pb = np.linspace(0, 1, 101); idx = np.digitize(ph, pb)
    ax[1, 1].plot((pb[1:] + pb[:-1]) / 2, [np.mean(r[idx == i]) if (idx == i).sum() else np.nan for i in range(1, 101)], "k.")
    ax[1, 1].axvline(0.5, ls=":", color="r"); ax[1, 1].set_title("full phase (secondary eclipse would be at 0.5)", fontsize=8)
    fig.tight_layout(); fig.savefig(folder / "transit.png"); plt.close(fig)
    if fit["sector_depths"]:
        fig, a = plt.subplots(figsize=(7, 3), dpi=90)
        s = [x[0] for x in fit["sector_depths"]]; dd = [x[1] * 1e6 for x in fit["sector_depths"]]; ee = [x[2] * 1e6 for x in fit["sector_depths"]]
        a.errorbar(range(len(s)), dd, ee, fmt="o"); a.set_xticks(range(len(s))); a.set_xticklabels(s, fontsize=6)
        a.axhline(fit["depth_ppm"], color="r"); a.set_xlabel("sector"); a.set_ylabel("depth ppm")
        a.set_title(f"depth per sector (consistency p={fit['sector_consistency_p']:.2g})", fontsize=8)
        fig.tight_layout(); fig.savefig(folder / "sector_depths.png"); plt.close(fig)

def package(tic, sid, sig, fit, reasons, d, verdict_row):
    folder = PKG / f"TIC{tic}_{sid}"
    folder.mkdir(parents=True, exist_ok=True)
    plots(folder, tic, d, fit)
    f = fit
    params = pd.DataFrame([{
        "TIC ID": tic, "Suggested name": f"TIC {tic}.01 (choose the next free TID.nn on ExoFOP)",
        "Discovery data source": "TESS", "Initial disposition": "PC",
        "Period (days)": round(f["period"], 7), "Period err": round(f["period_err"], 7),
        "Transit midpoint (BJD_TDB)": round(f["epoch_bjd"], 5), "Midpoint err (days)": round(f["epoch_err"], 5),
        "Depth (ppm)": round(f["depth_ppm"], 1), "Depth err (ppm)": round(f["depth_err_ppm"], 1),
        "Duration (hours)": round(f["duration_h"], 3), "Duration err (hours)": round(f["duration_err_h"], 3),
        "Rp/Rs": round(f["rp_rs"], 4), "Planet radius (Earth)": round(f["rp_re"], 2), "Stellar radius (Sun)": f["rstar"],
        "Sectors": " ".join(map(str, f["sectors"])), "Tag": "(your ExoFOP tag)", "Paper URL": "(required by ExoFOP: peer-reviewed paper)",
    }])
    params.to_csv(folder / "exofop_candidate_fields.csv", index=False)
    x = (((d["t"] - f["epoch_btjd"]) / f["period"] + 0.5) % 1 - 0.5) * f["period"]
    near = np.abs(x) < 3 * f["duration_h"] / 24
    pd.DataFrame({"BJD_TDB": d["t"][near] + 2457000, "phase_hours": x[near] * 24, "rel_flux_ppm": d["r"][near] * 1e6,
                  "err_ppm": d["sig"][near] * 1e6, "sector": d["sector"][near]}).to_csv(folder / "in_transit_data.csv", index=False)
    (folder / "data_sources.txt").write_text("\n".join(f["urls"]))
    (folder / "fit.json").write_text(json.dumps(f, indent=1, default=float))
    (folder / "REPORT.md").write_text(render_report(tic, sid, fit, reasons, verdict_row), encoding="utf-8")
    return str(folder)


def render_report(tic, sid, fit, reasons, verdict_row):
    """REPORT.md text from the stored review fit, reasons and signal row only (no light curve), so stored packages can be re-rendered
    when the report format changes (trust test B3: tools/rebuild_reports.py)."""
    f = fit
    if "rho_max_ratio" in f:
        dens_row = f"| Max transit-implied stellar density (b = 0) / catalogue density (near or above 1: consistent; flagged below 1/6) | {f['rho_max_ratio']:.2g} |"
    else:   # B3: a fit stored before decision 0059 was decided by the old rule, so the report prints the quantity that rule used
        dens_row = f"| Transit-implied stellar density (fitted b) / catalogue density (the rule that decided this review, before 8236a19 on 2026-12-14: flagged above 6 or below 1/6 when the flat fraction exceeds 0.2) | {f.get('rho_ratio', float('nan')):.2g} |"
    v = verdict_row
    blends = "\n".join(f"| {b['source_id']} | {b['sep_arcsec']} | {b['dG']} | {b['needed_depth']} |" for b in f["gaia_blends"]) or "| none | | | |"
    sec = "\n".join(f"| {s} | {dep*1e6:.0f} | {err*1e6:.0f} |" for s, dep, err in f["sector_depths"])
    md = f"""# Transit candidate on TIC {tic}

Status: {'SHORTLIST: passed every automated check, no known object on this ephemeris' if not reasons else
          ('UPDATE: ' if 'same object as' in '; '.join(reasons) else 'CAUTION: ' if 'never became a TOI' in '; '.join(reasons)
           else 'REJECTED: ') + '; '.join(reasons)}
Prepared {now()} by Vic (code version {code_version()}). Not yet submitted anywhere.

## Signal
| Parameter | Value | Uncertainty |
|---|---|---|
| Period (days) | {f['period']:.6f} | {f['period_err']:.6f} |
| Transit midpoint (BJD_TDB) | {f['epoch_bjd']:.5f} | {f['epoch_err']:.5f} |
| Depth (ppm) | {f['depth_ppm']:.0f} | {f['depth_err_ppm']:.0f} |
| Duration T14 (hours) | {f['duration_h']:.2f} | {f['duration_err_h']:.2f} |
| Rp/Rs | {f['rp_rs']:.4f} | |
| Planet radius (Earth radii, from Rs = {f['rstar']:.2f} Rsun, {f.get('rstar_source', 'TIC')}) | {f['rp_re']:.2f} | |
| Fitted depth significance | {f['depth_snr']:.1f} sigma | |
| Transits observed | {v.get('ntr')} | |

Star: TIC {tic}, RA {f['ra']:.5f}, Dec {f['dec']:.5f}, Tmag {f['tmag']}, Teff {f['teff']}, Gaia DR3 {f['gaia_source']}.
Known objects on this star: {f['known_on_star'] or 'none'}.

## Data and method
TESS SPOC 2-minute light curves ({f['n2min']} sectors) and TESS-SPOC full-frame-image light curves ({f['nffi']} sectors),
PDCSAP flux, quality flag 0. Sectors: {', '.join(map(str, f['sectors']))}. Binned to 10 minutes, detrended with a 1-day running median,
known planets on the star masked. Detected with a GPU box-least-squares search (periods 0.5-100 d); parameters from a trapezoid
transit fit (10-minute integration modelled), uncertainties from the fit covariance scaled by reduced chi2 ({f['red_chi2']:.2f}).
Exact input files are listed in data_sources.txt.

## Vetting
| Test | Result |
|---|---|
| Odd/even depth difference | {v.get('odd_even_sig'):.1f} sigma |
| Secondary eclipse (phase 0.25-0.75) | {v.get('secondary_sig'):.1f} sigma |
| In-transit centroid shift | {v.get('centroid_sig'):.1f} sigma |
| Largest single-transit share of signal | {v.get('max_single_frac'):.2f} |
| Depth consistent across sectors | p = {f['sector_consistency_p']:.2g} |
{dens_row}
| Gaia DR3 neighbours that could cause the dip (within 105") | {len(f['gaia_blends'])} |
| Matches a known TOI, CTOI or confirmed planet (incl. 2x-5x, 1/2-1/5) | {'yes' if any('matches known' in x for x in reasons) else 'no'} |

Depth per sector:
| Sector | Depth (ppm) | Error |
|---|---|---|
{sec}

Gaia neighbours bright enough to be the real source (needed eclipse depth <= 50%):
| Gaia DR3 source | Separation (") | Delta G | Eclipse depth needed |
|---|---|---|---|
{blends}

## Still needed before this can be called a planet
Pixel-level check of where the dip originates (difference imaging on the TESS target pixel files), statistical
false-positive probability (e.g. TRICERATOPS), ground-based photometry to confirm the dip is on the target,
high-resolution imaging, reconnaissance spectroscopy, and a mass measurement or statistical validation.

## Files
transit.png, sector_depths.png, exofop_candidate_fields.csv, in_transit_data.csv, fit.json, data_sources.txt
"""
    return md

def recheck_pending(c, pool, known, run_id=None, beat=lambda *a, **k: None, stopping=lambda: False, limit=25):
    """Decision 0050: reviews completed while Gaia did not answer are reviewed again once it does. Same status, reasons and star
    radius: only the record is completed (deep results kept). Anything different: the new review replaces the old one and its deep
    checks are cleared, so they run again on the full review. Returns (rechecked, changed)."""
    rows = c.execute("SELECT r.signal_id, r.status, r.reasons, r.fit FROM reviews r WHERE r.fit IS NOT NULL AND "
                     "json_array_length(json_extract(r.fit, '$.gaia_pending')) > 0 ORDER BY r.signal_id LIMIT ?", (limit,)).fetchall()
    if not rows: return 0, 0
    from . import gaia_dr4
    try: gaia_dr4.tap("SELECT TOP 1 source_id FROM gaiadr4.gaia_source", **GAIA_QUICK)
    except NetworkError: print(f"Gaia still not answering: {len(rows)}+ pending reviews wait", flush=True); return 0, 0
    cols = [x[1] for x in c.execute("PRAGMA table_info(signals)").fetchall()]; done = changed = 0
    for sid, old_status, old_reasons, old_fit in rows:
        if stopping(): break
        sig = c.execute("SELECT id,tic,period,t0,dur_h,depth_ppm,snr FROM signals WHERE id=?", (sid,)).fetchone()
        if not sig: continue
        beat(f"Gaia recheck TIC {sig[1]}")
        try: status, score, reasons, fit, d = review_signal(c, sig, pool, known)
        except Exception as ex: print("Gaia recheck error", sig[1], repr(ex)[:200], flush=True); continue
        if fit.get("gaia_pending"): continue                          # Gaia dropped out again: next run
        of = json.loads(old_fit); done += 1
        same = (status == old_status or old_status not in ("SHORTLIST", "UPDATE", "CAUTION", "REJECTED")) and "; ".join(reasons) == (old_reasons or "") \
               and abs(float(fit["rstar"]) - float(of.get("rstar", -1))) < 1e-9 and len(fit.get("gaia_blends") or []) == len(of.get("gaia_blends") or [])
        if same:
            c.execute("UPDATE reviews SET fit=? WHERE signal_id=?", (json.dumps(fit, default=float), sid))
            print(f"Gaia recheck TIC {sig[1]} signal {sid}: unchanged ({old_status})", flush=True)
        else:
            vrow = dict(zip(cols, c.execute("SELECT * FROM signals WHERE id=?", (sid,)).fetchone()))
            path = package(sig[1], sid, sig, fit, reasons, d, vrow) if status in ("SHORTLIST", "UPDATE", "CAUTION") else None
            c.execute("UPDATE reviews SET status=?, score=?, reasons=?, fit=?, package=?, deep=NULL, utc=?, run_id=? WHERE signal_id=?",
                      (status, score, "; ".join(reasons), json.dumps(fit, default=float), path, now(), run_id, sid)); changed += 1
            print(f"Gaia recheck CHANGED TIC {sig[1]} signal {sid}: {old_status} -> {status} {'; '.join(reasons)}", flush=True)
    return done, changed

def run(limit=None, only_new=True, run_id=None, beat=lambda *a, **k: None, stopping=lambda: False):
    from .ops.store import is_network_error
    c = connect(); c.execute(SCHEMA)
    known = load_known()
    with ThreadPoolExecutor(12) as pool:
        n, ch = recheck_pending(c, pool, known, run_id, beat, stopping)
        if n: print(f"Gaia recheck: {n} pending reviews completed, {ch} changed", flush=True)
    q = "select id,tic,period,t0,dur_h,depth_ppm,snr from signals where verdict='CANDIDATE' and kind='periodic'"
    if only_new:
        q += " and id not in (select signal_id from reviews)"
    rows = c.execute(q + " order by snr desc").fetchall()[:limit]
    print(f"reviewing {len(rows)} candidates", flush=True)
    cols = [x[1] for x in c.execute("PRAGMA table_info(signals)").fetchall()]
    with ThreadPoolExecutor(12) as pool:
        for row in rows:
            sid, tic = row[0], row[1]
            if stopping(): print("stop requested", flush=True); return
            beat(f"review TIC {tic}")
            try:
                status, score, reasons, fit, d = review_signal(c, row, pool, known)
                vrow = dict(zip(cols, c.execute("select * from signals where id=?", (sid,)).fetchone()))
                path = package(tic, sid, row, fit, reasons, d, vrow) if status in ("SHORTLIST", "UPDATE", "CAUTION") else None
                c.execute("insert or replace into reviews (signal_id,tic,status,score,reasons,fit,package,utc,run_id) values(?,?,?,?,?,?,?,?,?)",
                          (sid, tic, status, score, "; ".join(reasons), json.dumps(fit, default=float), path, now(), run_id))
                print(f"TIC {tic} P={fit['period']:.4f} depth={fit['depth_ppm']:.0f}+/-{fit['depth_err_ppm']:.0f} "
                      f"Rp={fit['rp_re']:.1f} -> {status} {'; '.join(reasons)}", flush=True)
            except Exception as ex:
                if is_network_error(ex):      # no row written: the next hourly review tries it again
                    print("review postponed (network)", tic, ex, flush=True); continue
                print("review error", tic, traceback.format_exc().splitlines()[-1], flush=True)
                c.execute("insert or replace into reviews (signal_id,tic,status,score,reasons,fit,package,utc,run_id) values(?,?,?,?,?,?,?,?,?)",
                          (sid, tic, "ERROR", 0, traceback.format_exc()[-300:], None, None, now(), run_id))

def main(mode="all", limit=None):
    """mode 'review': second-pass review only (minutes). 'deep': deep checks and outbox packages (up to hours). The
    supervisor runs them as two workers, so that slow deep checks never hold back the review of new candidates."""
    from .provenance import Run
    from .ops.store import Heart
    from .ops.stop import Stopper
    heart, stop = Heart(), Stopper()
    with Run("review" if mode == "all" else mode) as r:
        kw = dict(run_id=r.id, beat=heart.beat, stopping=stop.is_set)
        if mode in ("all", "review"): run(limit=limit, **kw)
        if mode in ("all", "deep") and not stop.is_set():
            from .deep import run as deep_run   # deep checks on every new SHORTLIST/UPDATE
            deep_run(**kw)
        if mode in ("all", "deep") and not stop.is_set():
            from .publish import run as publish_run   # STRONG + no prior report -> outbox package (never sends)
            publish_run()
        if mode == "deep" and not stop.is_set():         # decision 0016, shadow: stored in ffi_diff, read by nothing
            from .ops.platform import OPS
            from .ops.store import is_network_error
            from . import ffi_diff
            try: ffi_diff.shadow(OPS["shadow"]["ffi_diff_per_run"], **kw)
            except Exception as e:
                if not is_network_error(e): raise
                print("difference images postponed (network):", e, flush=True)
            from . import scores                          # decision 0025, shadow: table scores, read by nothing
            print(scores.shadow(), "signals with an ExoMiner++ score", flush=True)
            try:
                from . import gaia_dr4                      # decision 0028, shadow
                print(gaia_dr4.shadow(), "signals looked up in Gaia DR4", flush=True)
            except Exception as e:
                if not is_network_error(e): raise
                print("Gaia DR4 postponed (network):", e, flush=True)

if __name__ == "__main__":
    import sys
    from .ops.stop import run_worker
    a = sys.argv[1:]; mode = a.pop(0) if a and a[0] in ("review", "deep") else "all"
    run_worker(lambda: main(mode, int(a[0]) if a else None))
