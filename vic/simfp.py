"""Simulated astrophysical false positives for the flow calibration (decision 0063).

Kepler DR25 practice (Thompson et al. 2018; Coughlin 2017; Christiansen 2017): each vetting test is calibrated against signals
whose truth is known. truth.inject adds planets; truth.invert / truth.scramble make noise-only copies. This module adds
eclipsing-binary light curves injected into a real star's light curve:

  eb_secondary  planet-like primary eclipse plus a secondary eclipse at phase 0.5 (depth ratio 0.05-0.5, log-uniform)
  eb_oddeven    binary at period 2P with unequal eclipses (depth ratio 0.3-0.85); a search finds P and alternating depths
  eb_grazing    grazing eclipse (impact parameter beyond 1 - k): V-shaped, depth up to a few per cent

Primary depths 500-20,000 ppm, i.e. the planet-like regime where a blended or grazing binary is hard to tell from a planet.
Every draw is deterministic per (TIC, kind) so a run can be repeated exactly.
"""
import setuptools  # noqa: F401  (before batman on Python 3.12+)
import numpy as np, batman
from .truth import _rng, _copy, _TEFF, _U1, _U2

KINDS = ("eb_secondary", "eb_oddeven", "eb_grazing")


def _shape(t, sectors, t0, P, k, a_rs, b, u):
    """Eclipse shape (1 = out of eclipse), per sector with that sector's exposure time."""
    p = batman.TransitParams()
    p.t0, p.per, p.rp, p.a = t0, P, k, a_rs
    p.inc = float(np.degrees(np.arccos(min(b / a_rs, 1.0))))
    p.ecc, p.w, p.u, p.limb_dark = 0.0, 90.0, list(u), "quadratic"
    m = np.ones_like(t)
    for s in np.unique(sectors):
        w = sectors == s
        dt = float(np.median(np.diff(t[w]))) if w.sum() > 2 else 2 / 1440
        m[w] = batman.TransitModel(p, t[w], supersample_factor=5, exp_time=dt).light_curve(p)
    return m


def inject_eb(lc, rad, teff, tic, kind):
    """Return (light curve with a simulated eclipsing binary, parameters). rad in solar radii, teff in K."""
    if kind not in KINDS: raise ValueError(kind)
    g = _rng(tic, kind)
    t, sec = lc["t"], lc["sector"]
    base = float(t.max() - t.min())
    P = float(np.exp(g.uniform(np.log(1.0), np.log(min(15.0, max(base / 3, 1.1))))))
    teff = float(np.clip(teff if np.isfinite(teff) else 5500, 3000, 7000))
    u = (float(np.interp(teff, _TEFF, _U1)), float(np.interp(teff, _TEFF, _U2)))
    mass = rad if rad < 1.5 else 1.2
    t0 = float(t.min() + g.uniform(0, P))
    out = _copy(lc)
    if kind == "eb_grazing":
        k = float(g.uniform(0.15, 0.4))
        b = float(1 - k + g.uniform(0.1, 0.7) * k)            # beyond 1 - k: the companion never fully overlaps the disc
        a_rs = (mass * (P / 365.25) ** 2) ** (1 / 3) * 215.032 / rad
        m = _shape(t, sec, t0, P, k, a_rs, b, u)
        extra = dict(rp_rs=k, b=b)
    else:
        k = float(np.exp(g.uniform(np.log(0.0224), np.log(0.1414))))   # primary depth ~500-20,000 ppm
        b = float(g.uniform(0, 0.8))
        if kind == "eb_secondary":
            a_rs = (mass * (P / 365.25) ** 2) ** (1 / 3) * 215.032 / rad
            ratio = float(np.exp(g.uniform(np.log(0.05), np.log(0.5))))
            prim = _shape(t, sec, t0, P, k, a_rs, b, u)
            secd = _shape(t, sec, t0 + P / 2, P, k, a_rs, b, u)
            m = prim * (1 - ratio * (1 - secd))
            extra = dict(rp_rs=k, b=b, depth_ratio=ratio)
        else:                                                  # eb_oddeven: true period 2P, the search should find P
            a_rs = (mass * (2 * P / 365.25) ** 2) ** (1 / 3) * 215.032 / rad
            ratio = float(g.uniform(0.3, 0.85))
            odd = _shape(t, sec, t0, 2 * P, k, a_rs, b, u)
            even = _shape(t, sec, t0 + P, 2 * P, k, a_rs, b, u)
            m = odd * (1 - ratio * (1 - even))
            extra = dict(rp_rs=k, b=b, depth_ratio=ratio, true_period=2 * P)
    out["f"] = lc["f"] * m
    depth = float(1 - m.min())
    dur_h = _dur_hours(t, m, depth)
    params = dict(kind=kind, period=P, t0=t0 + 2457000.0, depth_ppm=depth * 1e6, dur_h=dur_h, **extra)
    return out, params


def _dur_hours(t, m, depth):
    """Duration of the deepest eclipse in hours (points below 1% of its depth), from the model itself."""
    i = int(np.argmin(m)); thr = 1 - 0.01 * depth
    lo = i
    while lo > 0 and m[lo - 1] < thr and t[i] - t[lo - 1] < 1: lo -= 1
    hi = i
    while hi < len(m) - 1 and m[hi + 1] < thr and t[hi + 1] - t[i] < 1: hi += 1
    return float((t[hi] - t[lo]) * 24) if hi > lo else 1.0
