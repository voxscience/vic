"""Trust test C3 (decision 0060), transit-level tests for one signal:
 (1) independent detrending: the raw PDCSAP light curve (10-minute bins) is detrended again with wotan's time-windowed biweight
     (Hippke et al. 2019; window 3 x T14, their recommendation for keeping the transit), transits NOT masked in the filter; the box
     depth at the signal's ephemeris must agree with Vic's running-median depth within 3 sigma and keep SNR >= 7;
 (2) individual transits: depth and mid-time of each transit (time shift fitted on a grid of +-0.5 T14 with the box model);
 (3) O-C: timing residuals against the linear ephemeris, chi2 and p-value (constant period), and the largest |O-C| / sigma.
Never on the live root.
  VIC_ROOT=<trial root> python tools/c3_check.py TIC PERIOD_D EPOCH_BJD DUR_H [OUT.json]"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys, os, json, sqlite3, numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy import stats


def box(t, r, w, P, t0, D):
    from vic.vet import box_fit
    f = box_fit(t, r, w, P, t0, D); return f["depth"], f["err"]


def trap(x, D, ing):
    """Unit-depth trapezoid: 1 inside the flat part, linear over ingress/egress of length ing, 0 outside (x from mid-transit)."""
    a = np.abs(x); return np.clip((D / 2 - a) / max(ing, 1e-6), 0, 1)


def beta_red(t, r, w, D, nmax=None):
    """Red-noise factor beta (Winn et al. 2008, time-averaging): rms of residuals binned to ~D/2 vs the white-noise expectation."""
    if len(r) < 50: return 1.0
    s1 = np.std(r); out = []
    for m in (5, 10, 15, 20):
        n = len(r) // m
        if n < 10: break
        sb = np.std(r[:n * m].reshape(n, m).mean(1)); out.append(sb / (s1 / np.sqrt(m) * np.sqrt(n / (n - 1))))
    return float(max(1.0, np.median(out))) if out else 1.0


OC_MIN_SNR = 10.0   # per-transit SNR at the linear ephemeris. Measured (tests/test_c3_timing.py, 20 seeds each): with all transits
                    # used, a strictly periodic transit gives p < 0.01 in 20/20 runs at per-transit SNR 2.7, 18/20 at 4.8, 9/20 at
                    # 6.8 and 1/20 at 12.8: individual timings are only Gaussian at high SNR (Carter et al. 2008; Price & Rogers 2014).


def oc_test(tr, min_snr=OC_MIN_SNR):
    """O-C chi2 against a refitted linear ephemeris, on transits with per-transit SNR >= min_snr only. Below 3 such transits the
    test is not run ('testable': False): a timing test with no power is reported as untested, not as passed or failed."""
    use = [x for x in tr if x.get("snr_fixed", 0) >= min_snr]
    if len(use) < 3:
        return dict(testable=False, n_used=len(use), n_transits=len(tr), min_snr=min_snr,
                    note=f"fewer than 3 transits with per-transit SNR >= {min_snr:g}: timing test not run")
    oc = np.array([x["oc_min"] for x in use]); oce = np.array([x["oc_err_min"] for x in use]); e = np.array([x["epoch"] for x in use])
    A = np.vstack([np.ones(len(use)), e]).T; W = 1 / oce ** 2
    coef = np.linalg.lstsq(A * np.sqrt(W)[:, None], oc * np.sqrt(W), rcond=None)[0]; res = oc - A @ coef
    # Outliers as Holczer et al. 2016 sec. 3: scatter = 1.4826 MAD; drop |residual| > 5 scatter + 3 sigma_t, then refit once.
    mad = 1.4826 * np.median(np.abs(res - np.median(res)))
    keep = np.abs(res) <= 5 * mad + 3 * oce
    if keep.sum() >= 3 and not keep.all():
        A, oc, oce, e, W = A[keep], oc[keep], oce[keep], e[keep], W[keep]
        coef = np.linalg.lstsq(A * np.sqrt(W)[:, None], oc * np.sqrt(W), rcond=None)[0]; res = oc - A @ coef
    chi2 = float(np.sum(res ** 2 * W)); dof = len(oc) - 2
    # Periodic TTV test whose p-value does not depend on the stated timing errors (Holczer 2016 sec. 4; Mazeh 2013): highest
    # Lomb-Scargle power of the O-C series against 10,000 random orderings of the same values.
    p_ls = None
    if len(oc) >= 6:
        from astropy.timeseries import LombScargle
        fr = np.linspace(1 / (e.max() - e.min() + 1), 0.5, 200)
        peak = lambda y: float(LombScargle(e, y, oce).power(fr).max())
        p0 = peak(res); rng = np.random.default_rng(0)
        p_ls = float((1 + sum(peak(rng.permutation(res)) >= p0 for _ in range(2000))) / 2001)
    return dict(testable=True, n_used=len(use), n_kept=int(len(oc)), n_transits=len(tr), min_snr=min_snr, chi2=chi2, dof=dof,
                p_constant_period=float(stats.chi2.sf(chi2, dof)), p_periodic_ttv_shuffle=p_ls,
                max_abs_resid_sigma=float(np.max(np.abs(res) / oce)),
                note="trapezoid timing with red-noise beta, MAD outlier clip; chi2 p relies on the timing errors, the shuffle p does not; "
                     "timing variation is called only at p <= 1e-3 (Holczer 2016 used 1e-4 with inspection)")


def transit_times(t, r, w, P, t0, D, flat=0.8, min_pts=5):
    """Per-epoch mid-time and depth with a trapezoid template (ingress = (1 - flat) D / 2), depth and baseline solved linearly at
    each trial shift (+-0.4 D, 161 steps). Timing error from a parabola through the chi2 minimum (Delta chi2 = 1), inflated by the
    red-noise factor beta of the out-of-transit residuals near that transit."""
    ing = max((1 - flat) * D / 2, 10 / 1440); ep = np.round((t - t0) / P).astype(int); out = []
    for e in np.unique(ep):
        tc = t0 + e * P; near = np.abs(t - tc) < 2 * D
        if (np.abs(t[near] - tc) < D / 2).sum() < min_pts or (np.abs(t[near] - tc) > D).sum() < min_pts: continue
        tt, rr, ww = t[near], r[near], w[near]; grid = np.linspace(-0.4 * D, 0.4 * D, 161); chi = np.full(len(grid), np.inf); sol = {}
        for k, dt in enumerate(grid):
            m = trap(tt - tc - dt, D, ing)
            if (m > 0.5).sum() < min_pts: continue
            A = np.vstack([np.ones_like(m), -m]).T; sw = np.sqrt(ww)
            c, *_ = np.linalg.lstsq(A * sw[:, None], rr * sw, rcond=None)
            chi[k] = float(np.sum(ww * (rr - A @ c) ** 2)); sol[k] = c
        k = int(np.argmin(chi))
        if not np.isfinite(chi[k]) or k in (0, len(grid) - 1): continue
        lo, hi = max(k - 4, 0), min(k + 5, len(grid))
        g, cc = grid[lo:hi], chi[lo:hi]; okp = np.isfinite(cc)
        a2 = np.polyfit(g[okp] - grid[k], cc[okp], 2)[0] if okp.sum() >= 3 else 0
        sig_t = 1 / np.sqrt(a2) if a2 > 0 else (grid[1] - grid[0]) * 4
        # depth at the linear ephemeris (no timing search), for the per-transit SNR: the grid search maximises depth, so the
        # best-shift depth is biased high and its SNR overstated in noise
        m0 = trap(tt - tc, D, ing); A0 = np.vstack([np.ones_like(m0), -m0]).T
        c0 = np.linalg.lstsq(A0 * np.sqrt(ww)[:, None], rr * np.sqrt(ww), rcond=None)[0]
        cov0 = np.linalg.inv((A0 * ww[:, None]).T @ A0)
        base, dep = sol[k]; resid = rr - (base - dep * trap(tt - tc - grid[k], D, ing))
        oot = np.abs(tt - tc - grid[k]) > D / 2 + ing; beta = beta_red(tt[oot], resid[oot], ww[oot], D)
        A = np.vstack([np.ones(len(tt)), -trap(tt - tc - grid[k], D, ing)]).T
        cov = np.linalg.inv((A * ww[:, None]).T @ A)
        if os.environ.get("C3_ERR") == "bb":
            # C3 v2 (decision 0084): timing error from a moving-block bootstrap of the residuals (blocks of one transit duration,
            # which carries the red noise), refitting the shift each time; the parabola error is kept as a floor
            rng = np.random.default_rng(int(e) + 7919); mod = base - dep * trap(tt - tc - grid[k], D, ing); res_ = rr - mod
            blk = max(3, int(np.sum(np.abs(tt - tc) < D / 2))); nb = int(np.ceil(len(tt) / blk)); sh = []
            for _ in range(60):
                starts = rng.integers(0, max(len(tt) - blk, 1), nb); idx = np.concatenate([np.arange(a, a + blk) for a in starts])[:len(tt)]
                rb = mod + res_[np.clip(idx, 0, len(tt) - 1)]; cb = np.full(len(grid), np.inf)
                for j, dt in enumerate(grid):
                    m = trap(tt - tc - dt, D, ing)
                    if (m > 0.5).sum() < min_pts: continue
                    A = np.vstack([np.ones_like(m), -m]).T; sw = np.sqrt(ww); c_, *_ = np.linalg.lstsq(A * sw[:, None], rb * sw, rcond=None)
                    cb[j] = float(np.sum(ww * (rb - A @ c_) ** 2))
                sh.append(grid[int(np.argmin(cb))])
            sig_bb = 1.4826 * float(np.median(np.abs(np.array(sh) - np.median(sh))))
            sig_t = max(sig_t * beta, sig_bb, (grid[1] - grid[0]) / 2); beta_used = 1.0
        else: beta_used = beta
        out.append(dict(epoch=int(e), tc_btjd=float(tc + grid[k]), oc_min=float(grid[k] * 1440), oc_err_min=float(sig_t * beta_used * 1440),
                        beta=beta, depth_ppm=float(dep * 1e6), depth_err_ppm=float(np.sqrt(cov[1, 1]) * beta * 1e6), n_pts=int(len(tt)),
                        snr_fixed=float(c0[1] / (np.sqrt(cov0[1, 1]) * beta))))
    return out


def group_times(t, r, w, P, t0, D, grp, flat=0.8, min_pts=5):
    """Mid-time per group of transits (one TESS sector each): the data within 2 D of every transit of the group are stacked on the
    phase of the linear ephemeris and fitted with the same trapezoid grid search as transit_times. For shallow transits no single
    event has the SNR for a timing (Holczer et al. 2016 use SNR-limited per-event times; TESS studies of shallow planets fit
    mid-times per sector), so the O-C series is per sector. Reported epoch = SNR-weighted mean epoch of the group."""
    ep = np.round((t - t0) / P).astype(int); out = []
    for g in np.unique(grp):
        m = grp == g; x = t[m] - (t0 + ep[m] * P); near = np.abs(x) < 2 * D
        if (np.abs(x[near]) < D / 2).sum() < min_pts or (np.abs(x[near]) > D).sum() < min_pts: continue
        res = transit_times(x[near], r[m][near], w[m][near], 1e9, 0.0, D, flat=flat, min_pts=min_pts)
        if not res: continue
        z = res[0]; z["epoch"] = float(np.mean(np.unique(ep[m][near]))); z["group"] = int(g); z["n_transits"] = int(len(np.unique(ep[m][near])))
        z.pop("tc_btjd", None); out.append(z)
    return out


def snr_groups(t, r, w, P, t0, D, target=1.2 * OC_MIN_SNR):
    """Consecutive transits merged in time order until the group's expected SNR (root-sum-square of the per-transit SNRs at the
    linear ephemeris) reaches 1.2 x the timing threshold (the stacked fit, with its red-noise factor, comes out ~10% below the
    root-sum-square); a short remainder joins the last group. Returns a group label per point
    (-1 = not near a usable transit). Used when single sectors are too weak (per-sector SNR ~5 for Vic's leading candidates)."""
    tr = transit_times(t, r, w, P, t0, D); ep = np.round((t - t0) / P).astype(int); lab = np.full(len(t), -1)
    groups, cur, acc = [], [], 0.0
    for z in sorted(tr, key=lambda z: z["epoch"]):
        cur.append(z["epoch"]); acc += max(z["snr_fixed"], 0) ** 2
        if np.sqrt(acc) >= target: groups.append(cur); cur, acc = [], 0.0
    if cur:
        if groups: groups[-1] += cur
        else: groups.append(cur)
    for k, g in enumerate(groups): lab[np.isin(ep, g)] = k
    return lab


def bin10(lc, minutes=10.0):
    """10-minute inverse-variance bins of the raw (not detrended) normalised flux, with propagated errors."""
    t, f, e = (np.asarray(lc[k], float) for k in ("t", "f", "e")); ok = np.isfinite(t + f + e) & (e > 0)
    t, f, e = t[ok], f[ok], e[ok]
    k = np.floor((t - t[0]) / (minutes / 1440)).astype(np.int64); _, inv = np.unique(k, return_inverse=True)
    w = 1 / e ** 2; sw = np.bincount(inv, w)
    return np.bincount(inv, w * t) / sw, np.bincount(inv, w * f) / sw, 1 / np.sqrt(sw)


def main():
    from vic.config import ROOT
    from vic.fetch import plan, download_star
    from vic.analyze import prepare
    from vic import campaign
    from wotan import flatten
    assert "/var/lib/vic" not in str(ROOT)
    tic, P, epoch, dur_h = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    out = sys.argv[5] if len(sys.argv) > 5 else None
    t0 = epoch - 2457000.0 if epoch > 2400000 else epoch; D = dur_h / 24
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    row = dict(zip(campaign.COLS, live.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (tic,)).fetchone()))
    with ThreadPoolExecutor(12) as pool: lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
    d = prepare(lc, row); w = 1 / d["sig"] ** 2
    d1, e1 = box(d["t"], d["r"], w, P, t0, D)
    t, f, e = bin10(lc)
    win = max(3 * D, 0.5)
    trend = flatten(t, f, method="biweight", window_length=win, edge_cutoff=0.0, break_tolerance=0.5, return_trend=True)[1]
    ok = np.isfinite(trend) & np.isfinite(f) & (trend > 0)
    t2, r2, s2 = t[ok], f[ok] / trend[ok] - 1, e[ok] / trend[ok]
    d2, e2 = box(t2, r2, 1 / s2 ** 2, P, t0, D)
    agree = abs(d2 - d1) / np.hypot(e1, e2)
    tr = transit_times(d["t"], d["r"], w, P, t0, D)
    oc_res = oc_test(tr)
    trg = group_times(d["t"], d["r"], w, P, t0, D, np.asarray(d["sector"]))
    oc_grp = oc_test(trg)
    lab = snr_groups(d["t"], d["r"], w, P, t0, D); m = lab >= 0
    trs = group_times(d["t"][m], d["r"][m], w[m], P, t0, D, lab[m])
    oc_snr = oc_test(trs)
    rep = dict(tic=tic, period=P, epoch_btjd=t0, dur_h=dur_h,
               detrend=dict(vic_running_median=dict(depth_ppm=d1 * 1e6, err_ppm=e1 * 1e6, snr=d1 / e1),
                            wotan_biweight=dict(window_d=win, depth_ppm=d2 * 1e6, err_ppm=e2 * 1e6, snr=d2 / e2),
                            agreement_sigma=float(agree), passes=bool(agree < 3 and d2 / e2 >= 7)),
               transits=tr, n_transits=len(tr), n_positive=int(sum(x["depth_ppm"] > 0 for x in tr)),
               oc=oc_res, sector_times=trg, oc_by_sector=oc_grp, snr_group_times=trs, oc_by_snr_group=oc_snr)
    s = json.dumps(rep, indent=1, default=float); print(json.dumps({k: v for k, v in rep.items() if k != "transits"}, default=float))
    if out: open(out, "w").write(s)


if __name__ == "__main__":
    main()
