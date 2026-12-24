"""Truth meter (council improvements 1 and 2): measured completeness and false-alarm rate.

For a fixed, reproducible sample of stars (selected by a hash of seed, method and TIC, so the same stars are
chosen on every run) the hunt searches extra copies of the star's own light curve:

- inject:   a synthetic limb-darkened transit (batman; Kreidberg 2015) multiplied into the RAW normalised flux,
            so detrending, the search and vetting all act on it exactly as on a real planet. Integration time
            per sector is taken from the data cadence (supersampled x5). Planet radius log-uniform in
            [rp_min_re, rp_max_re], period log-uniform in [p_min_d, min(p_max_d, baseline/2)], impact parameter
            uniform in [0, 0.9], epoch uniform within one period, circular orbit, a/R* from the catalogue
            star (main-sequence mass from radius, as in analyze.stellar).
- invert:   flux mirrored about its median (f -> 2 - f): real transits become brightenings and cannot be found,
            but instrumental and stellar noise keep their statistics (Kepler DR25 method, Thompson et al. 2018).
- scramble: whole sectors are reassigned to each other's time slots, keeping each sector's internal noise but
            breaking any true periodicity across sectors (adapted from Kepler's quarter scrambling).

Every detection in inverted/scrambled copies is a false alarm by construction; every injected planet has a
known answer. Quadratic limb-darkening coefficients are approximate TESS-band values interpolated in Teff
(close to Claret 2017 for dwarfs); they affect transit shape slightly, not detectability materially."""
import hashlib, setuptools  # noqa: F401  (setuptools must be imported before batman on Python 3.12+)
import numpy as np, batman
from .config import TRUTH
from .db import now

_TEFF = [3000, 4000, 5000, 6000, 7000]
_U1 = [0.20, 0.35, 0.42, 0.33, 0.26]
_U2 = [0.35, 0.30, 0.22, 0.23, 0.25]

def selected(tic, method, fraction=None, seed=None):
    fraction = TRUTH[f"{method}_fraction"] if fraction is None else fraction
    seed = TRUTH["seed"] if seed is None else seed
    h = int(hashlib.sha256(f"{seed}:{method}:{tic}".encode()).hexdigest()[:8], 16) / 2**32
    return h < fraction

def _rng(tic, method, k=0):
    key = f"{TRUTH['seed']}:{method}:{tic}:rng" + ("" if k == 0 else f":{k}")   # k=0 keeps v2.0 draws unchanged
    return np.random.default_rng(int(hashlib.sha256(key.encode()).hexdigest()[:8], 16))

def _copy(lc):
    out = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in lc.items()}
    return out

def inject(lc, rad, teff, tic, p_range=None, rp_re=None, b_max=0.9, tag="inject"):
    """Return (injected light curve, parameters). rad in solar radii, teff in K.
    Optional (defaults reproduce the gate's draws exactly): p_range (min, max) days, fixed rp_re, b_max, tag (seed stream)."""
    rng = _rng(tic, tag)
    t = lc["t"]; base = float(t.max() - t.min())
    pmin = p_range[0] if p_range else TRUTH["p_min_d"]
    pmax = min(p_range[1] if p_range else TRUTH["p_max_d"], max(base / 2, pmin * 1.01))
    P = float(np.exp(rng.uniform(np.log(pmin), np.log(pmax))))
    rp_draw = float(np.exp(rng.uniform(np.log(TRUTH["rp_min_re"]), np.log(TRUTH["rp_max_re"]))))
    rp_re = float(rp_re) if rp_re else rp_draw
    b = float(rng.uniform(0, b_max))
    t0 = float(t.min() + rng.uniform(0, P))
    mass = rad if rad < 1.5 else 1.2
    a_rs = (mass * (P / 365.25) ** 2) ** (1 / 3) * 215.032 / rad
    k = rp_re / 109.1 / rad
    teff = float(np.clip(teff if np.isfinite(teff) else 5500, 3000, 7000))
    u1, u2 = float(np.interp(teff, _TEFF, _U1)), float(np.interp(teff, _TEFF, _U2))
    p = batman.TransitParams()
    p.t0, p.per, p.rp, p.a = t0, P, k, a_rs
    p.inc = float(np.degrees(np.arccos(min(b / a_rs, 1.0))))
    p.ecc, p.w, p.u, p.limb_dark = 0.0, 90.0, [u1, u2], "quadratic"
    out = _copy(lc)
    model = np.ones_like(t)
    for s in np.unique(lc["sector"]):
        m = lc["sector"] == s
        dt = float(np.median(np.diff(t[m]))) if m.sum() > 2 else 2 / 1440
        tm = batman.TransitModel(p, t[m], supersample_factor=5, exp_time=dt)
        model[m] = tm.light_curve(p)
    out["f"] = lc["f"] * model
    depth = float(1 - model.min()) if model.min() < 1 else float(k ** 2)
    dur = P / np.pi * np.arcsin(min(1.0, np.sqrt(max((1 + k) ** 2 - b ** 2, 0)) / a_rs / np.sin(np.radians(p.inc))))
    phase = ((t - t0) / P + 0.5) % 1 - 0.5
    epochs = np.round((t - t0) / P)[np.abs(phase) * P < dur / 2]
    params = dict(period=P, t0=t0 + 2457000.0, rp_re=rp_re, rp_rs=k, b=b, a_rs=a_rs, u1=u1, u2=u2,
                  depth_ppm=depth * 1e6, dur_h=dur * 24, n_in_data=int(len(np.unique(epochs))))
    return out, params

def mask_known_raw(lc, known, f=1.5):
    """Remove in-transit points of catalogued objects at their REAL times, before any scramble/inversion, so
    that known planets cannot leak into false-alarm copies after their times are moved."""
    keep = np.ones(len(lc["t"]), bool)
    for k in known or []:
        try:
            P, ep, Dh = float(k["period"]), float(k["epoch"]) - 2457000.0, float(k["dur_h"])
            if not np.isfinite(Dh): Dh = 3.0
            if not (np.isfinite(P + ep) and P > 0): continue
            ph = ((lc["t"] - ep) / P + 0.5) % 1 - 0.5
            keep &= np.abs(ph) * P > f * max(Dh, 1.0) / 24 / 2
        except (TypeError, ValueError):
            continue
    if keep.all():
        return lc
    out = {k: (v[keep] if isinstance(v, np.ndarray) and len(v) == len(keep) else v) for k, v in lc.items()}
    return out

def invert(lc):
    out = _copy(lc); out["f"] = 2.0 - lc["f"]
    return out

def scramble(lc, tic, k=0):
    """Reassign sectors to each other's time slots (each sector keeps its own internal timing).
    k selects an independent permutation (k=0 is the hunt's; k>0 for per-star false-alarm tests)."""
    rng = _rng(tic, "scramble", k)
    secs = np.unique(lc["sector"])
    if len(secs) < 2:
        return None
    starts = {s: lc["t"][lc["sector"] == s].min() for s in secs}
    perm = rng.permutation(secs)
    while len(secs) > 1 and np.all(perm == secs):
        perm = rng.permutation(secs)
    out = _copy(lc)
    for s, slot in zip(secs, perm):
        m = lc["sector"] == s
        out["t"][m] = lc["t"][m] - starts[s] + starts[slot]
    order = np.argsort(out["t"])
    for key in ("t", "f", "e", "cx", "cy", "sector"):
        out[key] = out[key][order]
    return out

def match(params, signals, tol=0.01):
    """Was the injected planet recovered? Period within 1% (or a 1/2, 2x alias) and transit times aligned."""
    P0, T0, D = params["period"], params["t0"], params["dur_h"] / 24
    best = None
    for s in signals:
        if s.get("kind") != "periodic" or not s.get("period"): continue
        for n, label in ((1, "period"), (0.5, "half"), (2, "double")):
            if abs(s["period"] / (P0 * n) - 1) < tol:
                off = abs(((s["t0"] - T0) / P0 + 0.5) % 1 - 0.5) * P0
                if n == 2 or off < max(D, 2 / 24):
                    cand = (0 if label == "period" else 1, s, label)
                    if best is None or cand[0] < best[0]: best = cand
    if best is None:
        return dict(recovered=0, recovered_as=None, rec_period=None, rec_snr=None, rec_sde=None, rec_verdict=None, rec_flags=None)
    s = best[1]
    return dict(recovered=1, recovered_as=best[2], rec_period=s["period"], rec_snr=s.get("snr"), rec_sde=s.get("sde"),
                rec_verdict=s.get("verdict"), rec_flags=s.get("flags"))

def peak_fields(params, peak1):
    """First-pass strongest peak and whether it is the injected period (or a 1/2, 2x alias), within 1%."""
    if not peak1:
        return dict(peak_period=None, peak_snr=None, peak_sde=None, peak_match=0)
    P = peak1["period"]
    ok = params is not None and any(abs(P / (params["period"] * n) - 1) < 0.01 for n in (1, 0.5, 2))
    return dict(peak_period=P, peak_snr=peak1["snr"], peak_sde=peak1["sde"], peak_match=int(ok))

def record_nullpeak(c, run_id, tic, method, res, d):
    p = res.get("peak1")
    if not p: return
    c.execute("INSERT INTO nullpeaks(run_id, tic, method, peak_period, peak_snr, peak_sde, baseline_d, nsectors, utc) "
              "VALUES(?,?,?,?,?,?,?,?,?)", (run_id, tic, method, p["period"], p["snr"], p["sde"],
                                             float(d["t"].max() - d["t"].min()), int(len(np.unique(d["sector"]))), now()))

def record_injection(c, run_id, tic, params, row, cdpp, signals, peak1=None):
    m = match(params, signals)
    rec = dict(run_id=run_id, tic=tic, **params, tmag=row.get("tmag"), teff=row.get("teff"), rad=row.get("rad"),
               cdpp_ppm=cdpp, **m, **peak_fields(params, peak1), utc=now())
    c.execute(f"INSERT INTO injections({','.join(rec)}) VALUES({','.join('?' * len(rec))})", list(rec.values()))
    c.execute("INSERT OR REPLACE INTO truth_stars(tic, run_id, method, utc) VALUES(?,?,?,?)", (tic, run_id, "inject", now()))
    return m["recovered"]

def record_falsealarms(c, run_id, tic, method, signals):
    cols = ["run_id", "tic", "method", "rank", "kind", "period", "t0", "dur_h", "depth_ppm", "snr", "sde", "ntr",
            "verdict", "flags", "utc"]
    for s in signals:
        vals = [run_id, tic, method] + [s.get(k) for k in cols[3:-1]] + [now()]
        vals = [None if (isinstance(v, float) and not np.isfinite(v)) else v for v in vals]
        c.execute(f"INSERT INTO falsealarms({','.join(cols)}) VALUES({','.join('?' * len(cols))})", vals)
    c.execute("INSERT OR REPLACE INTO truth_stars(tic, run_id, method, utc) VALUES(?,?,?,?)", (tic, run_id, method, now()))
    return sum(1 for s in signals if s.get("verdict") == "CANDIDATE")
