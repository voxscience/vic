"""Binning, detrending and noise estimation."""
import numpy as np, pandas as pd
from .config import BIN_MIN, DETREND_WINDOW_D

def binlc(lc):
    t, f, e = lc["t"], lc["f"], lc["e"]
    dt = BIN_MIN / 1440.0
    k = np.floor((t - t[0]) / dt).astype(np.int64)
    u, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
    w = 1 / e**2
    sw = np.bincount(inv, w)
    out = dict(t=np.bincount(inv, w * t) / sw, f=np.bincount(inv, w * f) / sw, n=cnt)
    for c in ("cx", "cy"):
        v = np.nan_to_num(lc[c]); out[c] = np.bincount(inv, v) / cnt
    out["sector"] = lc["sector"][np.unique(inv, return_index=True)[1]]
    return out

def t14_max_d(rho_sun, period_d):
    """Longest (central, circular) transit duration in days for a star of density rho (solar units) at period P:
    a/R* = 4.206 P^(2/3) rho^(1/3) (P in days), T14 ~ P / (pi a/R*). Sun at 365 d gives a/R* = 215, T14 = 13 h."""
    aR = 4.206 * period_d ** (2 / 3) * max(rho_sun, 1e-3) ** (1 / 3)
    return period_d / (np.pi * aR)

def adaptive_window(rho_sun, baseline_d, pmax_d, factor=3.0, lo=0.5, hi=2.5):
    """Detrending window = factor x the longest transit the search can still find (Hippke et al. 2019 recommend
    ~3 x T14 for a biweight filter). Reference period: the longest period with >= 2 transits in the data, capped at pmax."""
    p_ref = min(pmax_d, max(baseline_d / 2, 10.0))
    return float(np.clip(factor * t14_max_d(rho_sun, p_ref), lo, hi))

WINDOWS = (0.5, 0.75, 1.0, 1.5, 2.0, 2.5)

def choose_window(b, cap_d, max_inflation=1.10):
    """Longest biweight window <= cap_d whose residual scatter (robust, 1.4826 MAD) is at most max_inflation x
    the scatter at the shortest window. Longer windows keep long transits; on variable stars they let the
    star's own variability through, which costs more than they gain (state/detrend_study.ecsv, decision 0006).
    Returns (window_d, {window: mad_ppm})."""
    from wotan import flatten
    t, f = b["t"], b["f"]
    mads, best = {}, WINDOWS[0]
    for w in [x for x in WINDOWS if x <= cap_d + 1e-9] or [WINDOWS[0]]:
        fl = flatten(t, f, method="biweight", window_length=w, edge_cutoff=0, break_tolerance=0.5)
        r = fl[np.isfinite(fl)] - 1
        mads[w] = float(1.4826 * np.median(np.abs(r - np.median(r))) * 1e6) if len(r) > 100 else np.inf
        if mads[w] <= max_inflation * mads[min(mads)]:
            best = w
        else:
            break
    return best, mads

def deep_dips(t, r, sig, ok, min_minutes):
    """Points more than 30 sigma low that look like a transit, not a glitch: a run of consecutive bins at least min_minutes
    long, away from the ramps within 0.5 d of a data gap. Glitches last one or two bins (decision 0012)."""
    low = ok & np.isfinite(sig) & (sig > 0) & (r <= -30 * sig); keep = np.zeros(len(t), bool); i = np.flatnonzero(low)
    if len(i) == 0: return keep
    br = np.flatnonzero(np.diff(t) > 0.5); first, last = np.r_[t[0], t[br + 1]], np.r_[t[br], t[-1]]
    for run in np.split(i, np.flatnonzero((np.diff(i) > 1) | (np.diff(t[i]) > 0.05)) + 1):
        g = np.searchsorted(first, t[run[0]], side="right") - 1
        if (t[run[-1]] - t[run[0]]) * 1440 + BIN_MIN >= min_minutes - 1e-6 and t[run[0]] - first[g] > 0.5 and last[g] - t[run[-1]] > 0.5:
            keep[run] = True
    return keep

def redetrend(d, P, t0, D, f=1.5):
    """The same running median, but taken from out-of-transit points only, so it cannot follow the transit (decision 0022).
    Where a window holds no such points the trend is interpolated. d is a detrended light curve."""
    if "f" not in d or d.get("detrend", ("median",))[0] != "median": return d
    ph = ((d["t"] - t0) / P + 0.5) % 1 - 0.5; out = np.abs(ph * P) > f * D / 2
    if out.sum() < 100: return d
    s = pd.Series(np.where(out, d["f"], np.nan), index=pd.to_datetime(d["t"], unit="D"))
    tr = s.rolling(f"{int(DETREND_WINDOW_D * 1440)}min", center=True, min_periods=12).median().values; ok = np.isfinite(tr)
    if ok.sum() < 100: return d
    r = d["f"] / np.interp(d["t"], d["t"][ok], tr[ok]) - 1; n = dict(d, r=r)
    if d.get("native"): n["native"] = dict(d["native"], r=d["native"]["r"] + np.interp(d["native"]["t"], d["t"], r - d["r"]))
    return n

def native(lc, d):
    """Unbinned points of the bins that detrending kept, divided by the same trend; noise per sector from their own scatter (decision 0024)."""
    dt = BIN_MIN / 1440.0; t = lc["t"]; kb = np.floor((d["t"] - t[0]) / dt).astype(np.int64); kn = np.floor((t - t[0]) / dt).astype(np.int64); m = np.isin(kn, kb)
    out = {k: np.asarray(lc[k])[m] for k in ("t", "f", "cx", "cy", "sector")}; trend = d["f"] / (1 + d["r"])
    out["r"] = out["f"] / np.interp(out["t"], d["t"], trend) - 1; out["sig"] = np.full(m.sum(), np.nan)
    for c in ("cx", "cy"): out[c] = np.nan_to_num(out[c])
    for s in np.unique(out["sector"]):
        i = out["sector"] == s; out["sig"][i] = 1.4826 * np.median(np.abs(out["r"][i] - np.median(out["r"][i])))
    ok = np.isfinite(out["r"]) & np.isfinite(out["sig"]) & (out["sig"] > 0) & (out["r"] < 4 * out["sig"])
    return {k: v[ok] for k, v in out.items()}

def detrend(b, method="median", window_d=None):
    """method 'median': centred running median, fixed window (v1 default).
    method 'biweight': Tukey biweight location (wotan; robust to transits and flares), window per star."""
    t, f = b["t"], b["f"]
    w = float(window_d or DETREND_WINDOW_D)
    if method == "biweight":
        from wotan import flatten
        _, trend = flatten(t, f, method="biweight", window_length=w, edge_cutoff=0, break_tolerance=0.5,
                           return_trend=True)
    else:
        s = pd.Series(f, index=pd.to_datetime(t, unit="D"))
        trend = s.rolling(f"{int(w*1440)}min", center=True, min_periods=12).median().values
    r = f / trend - 1
    ok = np.isfinite(r)
    # Per-sector robust noise, then drop upward outliers (flares) and extreme downward glitches.
    sig = np.full_like(r, np.nan)
    for sec in np.unique(b["sector"]):
        m = ok & (b["sector"] == sec)
        if m.sum() < 50:
            ok &= ~(b["sector"] == sec); continue
        sig[m] = 1.4826 * np.median(np.abs(r[m] - np.median(r[m])))
    from .config import SWITCHES, SAFE_RUN_MIN
    down = r > -30 * sig
    if SWITCHES.get("transit_safe_filter"): down |= deep_dips(t, r, sig, ok, SAFE_RUN_MIN)
    ok &= np.isfinite(sig) & (sig > 0) & (r < 4 * sig) & down
    # Edges of each continuous segment ramp; trim 0.25 d after any gap > 0.5 d.
    gap = np.r_[True, np.diff(t) > 0.5]
    start = np.maximum.accumulate(np.where(gap, t, -np.inf))
    ok &= (t - start) > 0.25
    gapn = np.r_[np.diff(t) > 0.5, True]
    end = np.minimum.accumulate(np.where(gapn, t, np.inf)[::-1])[::-1]
    ok &= (end - t) > 0.1
    keep = {k: v[ok] for k, v in b.items() if isinstance(v, np.ndarray)}
    keep["r"] = r[ok]; keep["sig"] = sig[ok]
    keep["detrend"] = (method, round(w, 3))   # provenance; a tuple, so per-point array slicing skips it
    return keep

def cdpp_ppm(d, hours=1.0):
    n = max(1, int(round(hours * 60 / BIN_MIN)))
    r = d["r"]
    if len(r) < 10 * n:
        return float("nan")
    m = np.convolve(r, np.ones(n) / n, mode="valid")
    return float(1.4826 * np.median(np.abs(m - np.median(m))) * 1e6)
