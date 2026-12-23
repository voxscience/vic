"""Measurement v3 (decision 0011): injections, scrambles, recovery criterion and miss taxonomy.

Injections (dist='leo', after Kunimoto et al. LEO-Vetter tests): period uniform in [1, min(p_max, span/2)] d, radius
log-uniform 0.5-16 Earth radii, impact parameter uniform 0-1, epoch uniform; redrawn until at least three transits
each have half of their duration covered by data. The transit is multiplied into the raw flux, as in truth.py.

Scrambles: the two orbits of each sector are swapped and whole sectors are permuted. Single-sector stars, which the
v2 sector shuffle could not scramble, get one null copy from the orbit swap.

Recovery: a detection matches an injection when the phase drift accumulated over the data span is at most one transit
duration (|dP| * span / P <= T14) and the epochs agree within T14/2. Aliases P/2, 2P, 3P, P/3 are tested the same way."""
import itertools, math, numpy as np, batman
from .config import TRUTH, CAND_SNR, CAND_SDE, CAND_MIN_TRANSITS, SNR_THRESHOLD, SDE_THRESHOLD, SETTINGS
from .truth import _rng, _copy, _TEFF, _U1, _U2
from .db import now

LEO = SETTINGS["truth_leo"]
ALIASES = ((1.0, "P"), (0.5, "P/2"), (2.0, "2P"), (3.0, "3P"), (1 / 3, "P/3"))

# ---------- injections ----------
def _cadence(lc):
    """Exposure spacing of every point (days), from its sector."""
    cad = np.empty(len(lc["t"]))
    for s in np.unique(lc["sector"]):
        m = lc["sector"] == s
        cad[m] = float(np.median(np.diff(lc["t"][m]))) if m.sum() > 2 else 2 / 1440
    return cad

def duration_d(P, k, b, a_rs):
    """Full transit duration T14 (days), circular orbit."""
    sini = math.sqrt(max(1 - (b / a_rs) ** 2, 1e-12))
    return P / math.pi * math.asin(min(1.0, math.sqrt(max((1 + k) ** 2 - b ** 2, 0)) / a_rs / sini))

def inject(lc, rad, teff, tic, k=0):
    """Return (injected light curve, parameters), or (None, None) if no draw gives three covered transits."""
    rng = _rng(tic, "inject-leo", k + 1)
    t = lc["t"]; span = float(t.max() - t.min()); cad = _cadence(lc)
    pmax = min(LEO["p_max_d"], span / 2)
    if pmax <= LEO["p_min_d"]: return None, None
    mass = rad if rad < 1.5 else 1.2
    teff = float(np.clip(teff if np.isfinite(teff) else 5500, 3000, 7000))
    u1, u2 = float(np.interp(teff, _TEFF, _U1)), float(np.interp(teff, _TEFF, _U2))
    for draw in range(LEO["max_redraws"]):
        P = float(rng.uniform(LEO["p_min_d"], pmax))
        rp = float(np.exp(rng.uniform(np.log(LEO["rp_min_re"]), np.log(LEO["rp_max_re"]))))
        b = float(rng.uniform(0, 1)); t0 = float(t.min() + rng.uniform(0, P))
        a_rs = (mass * (P / 365.25) ** 2) ** (1 / 3) * 215.032 / rad
        kr = rp / 109.1 / rad
        if a_rs <= 1 + kr: continue
        T14 = duration_d(P, kr, b, a_rs)
        ep = np.round((t - t0) / P).astype(np.int64)
        inn = np.abs(t - t0 - ep * P) < T14 / 2
        if not inn.any(): continue
        e0 = ep[inn].min()
        cover = np.bincount(ep[inn] - e0, cad[inn]) / T14
        n = int((cover >= 0.5).sum())
        if n >= LEO["min_transits"]: break
    else:
        return None, None
    p = batman.TransitParams()
    p.t0, p.per, p.rp, p.a = t0, P, kr, a_rs
    p.inc = float(np.degrees(np.arccos(min(b / a_rs, 1.0)))); p.ecc, p.w, p.u, p.limb_dark = 0.0, 90.0, [u1, u2], "quadratic"
    model = np.ones_like(t)
    near = np.abs(t - t0 - ep * P) < T14 / 2 + cad            # the model is exactly 1 elsewhere
    for s in np.unique(lc["sector"][near]):
        m = near & (lc["sector"] == s); dt = float(cad[m][0])
        model[m] = batman.TransitModel(p, t[m], supersample_factor=5, exp_time=dt).light_curve(p)
    out = _copy(lc); out["f"] = lc["f"] * model
    return out, dict(period=P, t0=t0 + 2457000.0, rp_re=rp, rp_rs=kr, b=b, a_rs=a_rs, u1=u1, u2=u2,
                     depth_ppm=float(1 - model.min()) * 1e6, dur_h=T14 * 24, n_in_data=n, span_d=span,
                     mean_depth=float(1 - model[inn].mean()), draws=draw + 1)

def in_transit(t, P, t0, dur_d):
    return np.abs(((t - t0) / P + 0.5) % 1 - 0.5) * P < dur_d / 2

def coverage(d, params):
    """(expected detector SNR, covered transits) of an injection in the light curve that is actually searched."""
    P, t0, D = params["period"], params["t0"] - 2457000.0, params["dur_h"] / 24
    inn = in_transit(d["t"], P, t0, D)
    if not inn.any(): return 0.0, 0
    ep = np.round((d["t"][inn] - t0) / P).astype(np.int64)
    need = 0.5 * max(D / (10 / 1440), 1.0)
    n = int((np.bincount(ep - ep.min()) >= need).sum())
    return float(params["mean_depth"] * np.sqrt(np.sum(1 / d["sig"][inn] ** 2))), n

# ---------- scrambles ----------
def _orbit_split(t):
    """Index where a sector's second orbit starts: the largest data gap in its middle, else the middle in time."""
    x = (t - t[0]) / max(t[-1] - t[0], 1e-9)
    g = np.diff(t); mid = (x[1:] > 0.3) & (x[1:] < 0.7)
    if mid.any():
        i = int(np.argmax(np.where(mid, g, -1)))
        if g[i] > 0.2: return i + 1
    return int(np.searchsorted(x, 0.5))

def n_scrambles(lc):
    """Number of distinct scrambled copies (sector orders x orbit swaps, minus the original)."""
    n = len(np.unique(lc["sector"]))
    return math.factorial(min(n, 8)) * 2 ** min(n, 8) - 1

def _arrangement(nsec, tic, k):
    """k-th (sector order, per-sector swap) for this star; never the original, never repeated."""
    if nsec <= 3:
        allx = [(p, s) for p in itertools.permutations(range(nsec)) for s in itertools.product((False, True), repeat=nsec)][0:]
        allx = [a for a in allx if not (a[0] == tuple(range(nsec)) and not any(a[1]))]
        order = _rng(tic, "scramble-orbits").permutation(len(allx))
        return allx[order[k]] if k < len(allx) else None
    rng = _rng(tic, "scramble-orbits", k + 1)
    while True:
        p = tuple(int(i) for i in rng.permutation(nsec)); s = tuple(bool(x) for x in rng.integers(0, 2, nsec))
        if p != tuple(range(nsec)): return p, s

def scramble(lc, tic, k=0):
    """Swap the orbits inside sectors and permute the sectors. None when no distinct copy number k exists."""
    secs = np.unique(lc["sector"]); arr = _arrangement(len(secs), tic, k)
    if arr is None: return None
    perm, swap = arr
    idx = [np.flatnonzero(lc["sector"] == s) for s in secs]
    starts = [lc["t"][i[0]] for i in idx]
    out = _copy(lc)
    for j, i in enumerate(idx):
        t = lc["t"][i] - starts[j]
        if swap[j]:
            c = _orbit_split(lc["t"][i])
            if 0 < c < len(t):
                gap = t[c] - t[c - 1]; second = t[c:] - t[c]
                t = np.concatenate([t[:c] + second[-1] + gap, second])
        out["t"][i] = t + starts[perm[j]]
    order = np.argsort(out["t"], kind="stable")
    for key in ("t", "f", "e", "cx", "cy", "sector"): out[key] = out[key][order]
    return out

# ---------- recovery and misses ----------
def compare(params, P, t0_bjd):
    """Best (class, drift in units of T14, epoch offset in days) of a detected ephemeris against the injection, or None."""
    P0, D, span = params["period"], params["dur_h"] / 24, params["span_d"]
    for n, label in ALIASES:
        Pn = n * P0
        drift = abs(P - Pn) * span / Pn / D
        if drift > 1: continue
        mod = min(P0, Pn)
        off = abs(((t0_bjd - params["t0"]) / mod + 0.5) % 1 - 0.5) * mod
        if off <= D / 2: return label, float(drift), float(off)
    return None

def classify(params, signals, peak1, n_transits):
    """Outcome of one injection. Returns the injections-table columns plus '_signal' (the matching detection).
    outcome: recovered (exact period, CANDIDATE) | vetted_out:<flags> | below_threshold | alias:<class> | masked_out |
    no_detection."""
    hits = []
    for s in signals:
        if s.get("kind") != "periodic" or not s.get("period"): continue
        m = compare(params, s["period"], s["t0"])
        if m: hits.append((m[0] != "P", s.get("verdict") != "CANDIDATE", s["rank"], m, s))
    hits.sort(key=lambda h: h[:3])
    pk = compare_period(params, peak1["period"]) if peak1 else None
    out = dict(recovered=0, recovered_as=None, rec_period=None, rec_snr=None, rec_sde=None, rec_verdict=None, rec_flags=None,
               match_class=None, phase_drift=None, epoch_off_d=None, peak_period=peak1["period"] if peak1 else None,
               peak_snr=peak1["snr"] if peak1 else None, peak_sde=peak1["sde"] if peak1 else None, peak_match=int(pk == "P"),
               _signal=None)
    if hits:
        exact, _, _, (label, drift, off), s = hits[0]; exact = not exact
        out.update(recovered=int(exact), recovered_as=label, match_class=label, phase_drift=drift, epoch_off_d=off, rec_period=s["period"],
                   rec_snr=s.get("snr"), rec_sde=s.get("sde"), rec_verdict=s.get("verdict"), rec_flags=s.get("flags"), _signal=s)
        fl = [f for f in (s.get("flags") or "").split(",") if f]
        if not exact: o = f"alias:{label}"
        elif s.get("verdict") == "CANDIDATE": o = "recovered"
        elif s.get("verdict") == "KNOWN": o = "vetted_out:matches-known-object"
        elif fl: o = "vetted_out:" + "+".join(fl)
        else: o = "below_threshold"                    # detected, but under the CANDIDATE SNR / SDE
    elif n_transits < CAND_MIN_TRANSITS: o = "masked_out"   # its transits were cut by detrending, gaps or known-object masks
    elif pk == "P" and (peak1["snr"] < SNR_THRESHOLD or peak1["sde"] < SDE_THRESHOLD): o = "below_threshold"
    else: o = "no_detection"
    out["outcome"] = o
    return out

def compare_period(params, P):
    """Alias class from the period alone (used for the strongest first-pass peak, which has no refined epoch)."""
    D = params["dur_h"] / 24
    for n, label in ALIASES:
        # allow one grid step as well: the unrefined peak is only good to about half a duration of drift
        if abs(P - n * params["period"]) * params["span_d"] / (n * params["period"]) / D <= 1.5: return label
    return None

INJ_COLS = ("period", "t0", "rp_re", "rp_rs", "b", "a_rs", "u1", "u2", "depth_ppm", "dur_h", "n_in_data", "span_d")

def record_injection(c, run_id, tic, k, params, row, cdpp, cls, exp_snr, n_transits):
    rec = dict(run_id=run_id, tic=tic, k=k, dist="leo", **{x: params[x] for x in INJ_COLS}, tmag=row.get("tmag"), teff=row.get("teff"),
               rad=row.get("rad"), cdpp_ppm=cdpp, exp_snr=exp_snr, n_transits=n_transits,
               **{a: b for a, b in cls.items() if not a.startswith("_")}, utc=now())
    return c.execute(f"INSERT INTO injections({','.join(rec)}) VALUES({','.join('?' * len(rec))})", list(rec.values())).lastrowid

def record_copy(c, run_id, tic, method, k, signals, res, d):
    per = [s for s in signals if s.get("kind") == "periodic"]; p = res.get("peak1") or {}
    c.execute("INSERT OR REPLACE INTO truth_copies(tic, method, k, run_id, n_tce, n_candidate, max_snr, peak_snr, peak_sde, baseline_d, "
              "nsectors, utc) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
              (tic, method, k, run_id, len(per), sum(s["verdict"] == "CANDIDATE" for s in per), max((s["snr"] for s in per), default=None),
               p.get("snr"), p.get("sde"), float(d["t"].max() - d["t"].min()) if len(d["t"]) else None, int(len(np.unique(d["sector"]))), now()))
