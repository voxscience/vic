"""Refine a BLS peak on the CPU and run standard false-positive checks."""
import numpy as np
from .bls_gpu import central_duration_d

def box_fit(t, r, w, P, t0, D):
    ph = ((t - t0) / P + 0.5) % 1 - 0.5
    inn = np.abs(ph * P) < D / 2
    a = w[inn].sum(); W = w.sum()
    if a <= 0 or a >= 0.98 * W:
        return dict(depth=0, err=np.inf, dchi2=0, n_in=0, inn=inn)
    c = (w[inn] * r[inn]).sum() - a * (w * r).sum() / W
    depth = -c / a / (1 - a / W)
    dchi2 = c * c / (a * (1 - a / W))
    return dict(depth=depth, err=1 / np.sqrt(a * (1 - a / W)), dchi2=dchi2 if c < 0 else 0, n_in=int(inn.sum()), inn=inn)

def refine(t, r, w, P, t0, D, rho):
    """Local grid in period, epoch and duration around the GPU peak (decision 0043: same grid, same fits, same order of comparison as
    refine_reference; the phase is computed once per period and epoch, and only points that can fall inside the longest trial
    duration enter the sums, so about 7 times fewer passes over the light curve)."""
    W = w.sum(); WR = (w * r).sum()
    def fits(p, tt, dds):
        x = np.abs((((t - tt) / p + 0.5) % 1 - 0.5) * p)
        near = x < dds.max() / 2; xn, wn, rn = x[near], w[near], r[near]
        out = []
        for dd in dds:
            inn = xn < dd / 2; wi = wn[inn]; a = wi.sum()
            if a <= 0 or a >= 0.98 * W: out.append(0); continue
            c = (wi * rn[inn]).sum() - a * WR / W
            out.append(c * c / (a * (1 - a / W)) if c < 0 else 0)
        return out
    best = (fits(P, t0, np.array([D]))[0], P, t0, D)
    base = t.max() - t.min()
    for _ in range(2):
        _, P, t0, D = best
        dP = P * D / base / 2; dds = D * np.array([0.6, 0.75, 0.9, 1.0, 1.15, 1.35, 1.6])
        for p in P + dP * np.linspace(-2, 2, 9):
            for tt in t0 + D * np.linspace(-0.5, 0.5, 11):
                for dd, x in zip(dds, fits(p, tt, dds)):
                    if x > best[0]:
                        best = (x, p, tt, dd)
    _, P, t0, D = best
    t0 = t0 + P * np.round((np.median(t) - t0) / P)  # reference epoch near data middle
    return P, t0, D

def refine_reference(t, r, w, P, t0, D, rho):
    """The v3 refine, kept for the equality test (tests/test_refine_fast.py)."""
    best = (box_fit(t, r, w, P, t0, D)["dchi2"], P, t0, D)
    base = t.max() - t.min()
    for _ in range(2):
        _, P, t0, D = best
        dP = P * D / base / 2
        for p in P + dP * np.linspace(-2, 2, 9):
            for tt in t0 + D * np.linspace(-0.5, 0.5, 11):
                for dd in D * np.array([0.6, 0.75, 0.9, 1.0, 1.15, 1.35, 1.6]):
                    x = box_fit(t, r, w, p, tt, dd)["dchi2"]
                    if x > best[0]:
                        best = (x, p, tt, dd)
    _, P, t0, D = best
    t0 = t0 + P * np.round((np.median(t) - t0) / P)  # reference epoch near data middle
    return P, t0, D

def step(d):
    """Days between points, for every point: the median spacing in its sector. With [phase3] cadence_count off: 10 min everywhere, which
    is wrong for sectors 1-26 of the full-frame images (one point per 30 min): no transit there ever has enough points (decision 0032)."""
    from .config import SWITCHES
    out = np.full(len(d["t"]), 10 / 1440)
    if SWITCHES.get("cadence_count") and "sector" in d and len(out) > 1:
        for s in np.unique(d["sector"]):
            m = d["sector"] == s
            if m.sum() > 2: out[m] = max(10 / 1440, float(np.median(np.diff(d["t"][m]))))
    return out

def per_transit(t, r, w, P, t0, D, dt=None):
    ep = np.round((t - t0) / P).astype(np.int64)
    inn = np.abs(t - t0 - ep * P) < D / 2
    out = []
    for e in np.unique(ep[inn]):
        m = inn & (ep == e)
        near = (ep == e) & (np.abs(t - t0 - e * P) < 3 * D) & ~inn
        exp_bins = D / (10 / 1440 if dt is None else float(np.median(dt[m])))
        if m.sum() < 0.5 * exp_bins or near.sum() < 3:
            continue
        a = w[m].sum(); c = (w[m] * (r[m] - np.average(r[near], weights=w[near]))).sum()
        out.append((int(e), -c / a, 1 / np.sqrt(a)))
    return out

def red_noise(t, r, w, P, t0, D):
    """Correlated noise on the transit timescale (Pont et al. 2006; estimated as in LEO-Vetter, after Hartman & Bakos 2016):
    scatter of out-of-transit bins of length D beyond what white noise explains."""
    ph = ((t - t0) / P + 0.5) % 1 - 0.5
    o = np.abs(ph * P) > D
    if o.sum() < 100: return 0.0
    _, k = np.unique(np.floor((t[o] - t[0]) / D).astype(np.int64), return_inverse=True)
    sw, n = np.bincount(k, w[o]), np.bincount(k); m = np.bincount(k, w[o] * r[o]) / sw
    use = n >= max(1, 0.5 * np.median(n))
    if use.sum() < 10: return 0.0
    sw, m = sw[use], m[use]; var = np.average((m - np.average(m, weights=sw)) ** 2, weights=sw)
    return float(np.sqrt(max(var - len(sw) / sw.sum(), 0.0)))

def vet(d, P, t0, D, rho, rstar, known):
    t, r, w = d["t"], d["r"], 1 / d["sig"] ** 2
    fit = box_fit(t, r, w, P, t0, D)
    snr = fit["depth"] / fit["err"]
    tr = per_transit(t, r, w, P, t0, D, step(d))
    ntr = len(tr); sig_r = red_noise(t, r, w, P, t0, D)
    snr_pink = fit["depth"] / np.sqrt(fit["err"] ** 2 + sig_r ** 2 / max(ntr, 1))
    s2 = np.array([(dep / er) ** 2 for _, dep, er in tr]) if tr else np.array([0.0])
    max_single = float(s2.max() / max(s2.sum(), 1e-9))
    # The signal must be present in both the earlier and the later half of the transits.
    h = len(s2) // 2
    halves = min(np.sqrt(s2[:h].sum()), np.sqrt(s2[h:].sum())) if len(s2) >= 2 else 0.0
    # odd / even depths
    odd = [(dep, er) for e, dep, er in tr if e % 2]; even = [(dep, er) for e, dep, er in tr if not e % 2]
    def comb(v):
        if not v: return np.nan, np.nan
        wv = np.array([1 / er**2 for _, er in v]); return np.sum(wv * [x for x, _ in v]) / wv.sum(), 1 / np.sqrt(wv.sum())
    (do, eo), (de, ee) = comb(odd), comb(even)
    oe = float(abs(do - de) / np.hypot(eo, ee)) if np.isfinite(do + de) else 0.0
    # secondary eclipse: best dip of the same duration at phases 0.25-0.75
    sec, sec_depth = 0.0, 0.0
    for ph in np.linspace(0.25, 0.75, 41):
        s = box_fit(t, r, w, P, t0 + ph * P, D)
        if s["depth"] > 0 and s["depth"] / s["err"] > sec:
            sec, sec_depth = s["depth"] / s["err"], s["depth"]
    # centroid shift in transit vs nearby out of transit
    ep = np.round((t - t0) / P); dt = np.abs(t - t0 - ep * P)
    inn = dt < D / 2; near = (dt > D) & (dt < 3 * D)
    cen = 0.0
    if inn.sum() > 5 and near.sum() > 10:
        for c in ("cx", "cy"):
            v = d[c]
            if np.all(v == 0): continue
            sd = 1.4826 * np.median(np.abs(v[near] - np.median(v[near])))
            if sd > 0:
                shift = abs(np.median(v[inn]) - np.median(v[near]))
                cen = max(cen, shift / (1.2533 * sd * np.sqrt(1 / inn.sum() + 1 / near.sum())))
    # Out-of-transit phase curve should be flat; a periodic wobble means stellar variability.
    ph = ((t - t0) / P + 0.5) % 1 - 0.5
    oot = np.abs(ph * P) > 1.5 * D
    pb = np.floor((ph[oot] + 0.5) * 20).astype(int)
    var_z, var_amp = 0.0, 0.0
    if oot.sum() > 200:
        sw = np.bincount(pb, w[oot], 20); swr = np.bincount(pb, w[oot] * r[oot], 20)
        okb = sw > 0
        m = swr[okb] / sw[okb]; m0 = swr.sum() / sw.sum()
        chi = np.sum((m - m0) ** 2 * sw[okb]); dof = okb.sum() - 1
        var_z = float((chi - dof) / np.sqrt(2 * max(dof, 1)))
        var_amp = float(np.max(np.abs(m - m0)))
    dur_ratio = D / central_duration_d(P, rho)
    rp = float(np.sqrt(max(fit["depth"], 0)) * rstar * 109.1)
    flags = []
    depth = max(fit["depth"], 1e-9)
    # Each check needs both statistical significance and an effect that is large next to the transit.
    if oe > 4 and abs(do - de) > 0.2 * depth: flags.append("odd/even")
    if sec > 5 and sec_depth > 0.15 * depth: flags.append("secondary")
    if cen > 5: flags.append("centroid")
    if max_single > 0.6 and ntr >= 2: flags.append("one-transit-dominates")
    if ntr < 3: flags.append("too-few-transits")
    if halves < 3: flags.append("not-in-both-halves")
    if var_z > 5 and var_amp > 0.3 * depth: flags.append("variable-star")
    if rp > 22: flags.append("too-large(EB?)")
    if dur_ratio > 2.0 or dur_ratio < 0.25: flags.append("duration-vs-star")
    for alias in (13.7, 27.4, 1.0, 0.5, 2.0):
        if abs(P / alias - 1) < 0.003: flags.append("systematic-period")
    match = None
    for k in known:
        try:
            kp = float(k["period"])
        except (TypeError, ValueError):
            continue
        if not np.isfinite(kp) or kp <= 0: continue
        from .known import alias
        a = alias(P, kp, tol=0.005)
        if a is not None:
            match = f"{k['toi']}" + (f" ({a})" if a else "")
    return dict(depth_ppm=float(fit["depth"] * 1e6), snr=float(snr), snr_pink=float(snr_pink), ntr=ntr, rp_re=rp, odd_even_sig=oe,
                secondary_sig=float(sec), max_single_frac=max_single, centroid_sig=float(cen),
                dur_ratio=float(dur_ratio), known=match, flags=flags,
                odd_even_diff=float(abs(do - de) / depth) if np.isfinite(do + de) else None, secondary_ppm=float(sec_depth * 1e6),
                min_half_snr=float(halves), var_z=float(var_z), var_amp_ppm=float(var_amp * 1e6))

def mask(d, P, t0, D, f=1.5):
    ph = ((d["t"] - t0) / P + 0.5) % 1 - 0.5
    keep = np.abs(ph * P) > f * D / 2
    out = {k: (v[keep] if isinstance(v, np.ndarray) and len(v) == len(keep) else v) for k, v in d.items()}
    for k in ("native", "slow"):
        if d.get(k): out[k] = mask(d[k], P, t0, D, f)
    return out

def aliases(t, r, w, P, t0, D, rho, pmin, pmax, gain):
    """P/2, 2P and 3P against P (decision 0021): the period whose box explains most, if it beats P by the factor gain."""
    base = box_fit(t, r, w, P, t0, D)["dchi2"]; best = (gain * base, P, t0, D)
    for q, shifts in ((P / 2, (0,)), (2 * P, (0, 1)), (3 * P, (0, 1, 2))):
        if not pmin <= q <= pmax: continue
        for k in shifts:
            p, tt, dd = refine(t, r, w, q, t0 + k * P, D, rho); x = box_fit(t, r, w, p, tt, dd)["dchi2"]
            if x > best[0] and len(per_transit(t, r, w, p, tt, dd)) >= 2: best = (x, p, tt, dd)
    return best[1:]

def single_events(d, min_snr):
    """Lone dips that stand out more than the star's own brightenings of the same shape.
    A noisy or variable star makes upward events as often as downward ones; a transit only goes down."""
    up = _singles(d, -1.0, 0.0)
    floor = max(min_snr, 2.0 * (up[0][0] if up else 0.0))
    found = _singles(d, 1.0, floor)
    if not found:
        return []
    # A genuine single transit is unique: a second dip at half its strength means a repeating
    # signal (eclipsing binary or a planet the periodic search should handle) or systematics.
    others = _singles(d, 1.0, 0.5 * found[0][0])
    if len(others) > 1:
        return []
    return found[:1]

def _singles(d, sign, min_snr):
    t, r, w = d["t"], sign * d["r"], 1 / d["sig"] ** 2
    best = []
    if len(t) == 0: return best
    cw = np.r_[0, np.cumsum(w)]; cwr = np.r_[0, np.cumsum(w * r)]; cn = np.r_[0, np.cumsum(step(d) * 144)]      # time covered, in units of 10 min
    def win(lo, hi):
        i, j = np.searchsorted(t, lo), np.searchsorted(t, hi)
        return cw[j] - cw[i], cwr[j] - cwr[i], cn[j] - cn[i] + 1e-6
    binw = 10 / 1440
    for D_h in (2, 3, 4.5, 6, 9):
        D = D_h / 24
        tc = np.arange(t.min() + D, t.max() - D, D / 4)
        a, b, n = win(tc - D / 2, tc + D / 2)
        a1, b1, n1 = win(tc - 4 * D, tc - D); a2, b2, n2 = win(tc + D, tc + 4 * D)
        ok = (n >= 0.6 * D / binw) & (n1 >= 0.5 * 3 * D / binw) & (n2 >= 0.5 * 3 * D / binw)
        with np.errstate(divide="ignore", invalid="ignore"):
            dep = (b1 + b2) / (a1 + a2) - b / a
            s = dep * np.sqrt(a)
        for k in np.flatnonzero(ok & (s >= min_snr)):
            best.append((float(s[k]), float(tc[k]), D, float(dep[k])))
    best.sort(reverse=True)
    out = []
    for s, tc, D, dep in best:
        if all(abs(tc - o[1]) > 1.0 for o in out):
            out.append((s, tc, D, dep))
        if len(out) >= 3: break
    return out

def duo_events(d, min_snr, rho, pmin=15.0):
    """Two dips of the same depth and length and no third one (decision 0030). Returns (snr, t1, t2, dur, depth, periods) or None.
    periods: every dt/n of at least pmin days whose other transits all fall where there is no data."""
    ev = _singles(d, 1.0, min_snr)[:2]
    if len(ev) < 2: return None
    away = np.all([np.abs(d["t"] - e[1]) > 1.5 for e in ev], axis=0)     # next to a dip, detrending leaves shoulders that are not noise
    rest = {k: (v[away] if isinstance(v, np.ndarray) and len(v) == len(away) else v) for k, v in d.items()}
    up, third = _singles(rest, -1.0, 0.0), _singles(rest, 1.0, 0.0)
    if up and ev[1][0] < 1.5 * up[0][0] or third and third[0][0] > 0.65 * ev[1][0]: return None
    (s1, a, D1, x1), (s2, b, D2, x2) = sorted(ev, key=lambda e: e[1])
    if abs(x1 - x2) > 3 * np.hypot(x1 / s1, x2 / s2) + 0.1 * max(x1, x2) or max(D1, D2) > 2.3 * min(D1, D2): return None
    dt = b - a; t = d["t"]; D = (D1 + D2) / 2; per = []
    for n in range(1, int(dt / pmin) + 1):
        P = dt / n; k = np.arange(np.ceil((t.min() - a) / P), np.floor((t.max() - a) / P) + 1)
        seen = [a + i * P for i in k if i not in (0, n) and np.searchsorted(t, a + i * P + D / 4) - np.searchsorted(t, a + i * P - D / 4) >= 0.5 * (D / 2) * 144]
        if not seen: per.append(P)
    return (float(np.hypot(s1, s2)), a, b, D, (x1 + x2) / 2, per) if per else None
