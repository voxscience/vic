"""Re-rank the queue by TOTAL usable TESS coverage (2-min + TESS-SPOC FFI sectors), not 2-min sectors alone.

Why: both genuinely new signals found so far were small planets at 16-30 d on stars with many sectors where 2-min and
FFI data combined give enough transits, while 2-min-only searches had too few. FFI sectors come from tess-point;
only sectors whose light curves exist at MAST (state/sectors.json) count, weighted 0.7 because not every star in an
FFI has a TESS-SPOC light curve. The 'already caught by SPOC' discount still uses 2-min sectors only.
Called at the end of every target refresh; can also be run alone: python -m vic.rank"""
import json, time, numpy as np
from .config import STATE
from .db import connect
from .targets import priority

def _unit(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], axis=-1)

def ffi_sectors_geom(ra, dec, sectors, half_deg=12.0):
    """Fast camera-footprint test from tess-point's published pointing table (camera boresights per sector):
    gnomonic projection onto each camera's tangent plane, oriented along the camera stack, |x|,|y| < 12 deg.
    Ignores CCD gaps (~2% of the field). Validated against tess-point (tools/tp_check.py). Returns bool [star, sector]."""
    import tess_stars2px as tp
    pt = tp.TESS_Spacecraft_Pointing_Data()
    idx = {int(s): i for i, s in enumerate(pt.sectors)}
    S = _unit(ra, dec)                                   # (n, 3)
    lim = np.tan(np.radians(half_deg))
    out = np.zeros((len(ra), len(sectors)), bool)
    for j, sec in enumerate(sectors):
        if sec not in idx: continue
        k = idx[sec]
        C = _unit(pt.camRa[:, k], pt.camDec[:, k])      # (4, 3)
        for cam in range(4):
            c = C[cam]
            other = C[3] if cam < 3 else C[0]
            t = other - np.dot(other, c) * c; t /= np.linalg.norm(t)
            w = np.cross(c, t)
            sc = S @ c
            ok = sc > 0.5
            x = (S @ t) / np.where(ok, sc, 1); y = (S @ w) / np.where(ok, sc, 1)
            out[:, j] |= ok & (np.abs(x) < lim) & (np.abs(y) < lim)
    return out

_PT = None
def _pointing():
    global _PT
    if _PT is None:
        import tess_stars2px as tp
        _PT = tp.TESS_Spacecraft_Pointing_Data()
    return _PT

def cameras_geom(ra, dec, sectors, half_deg=12.0):
    """Camera (1-4) observing each star in each sector, 0 if none: same footprint test as ffi_sectors_geom."""
    pt = _pointing()
    idx = {int(s): i for i, s in enumerate(pt.sectors)}
    S = _unit(np.atleast_1d(ra), np.atleast_1d(dec)); lim = np.tan(np.radians(half_deg))
    out = np.zeros((len(S), len(sectors)), np.int8)
    for j, sec in enumerate(sectors):
        if sec not in idx: continue
        C = _unit(pt.camRa[:, idx[sec]], pt.camDec[:, idx[sec]])
        for cam in range(4):
            c = C[cam]; other = C[3] if cam < 3 else C[0]
            t = other - np.dot(other, c) * c; t /= np.linalg.norm(t); w = np.cross(c, t)
            sc = S @ c; ok = sc > 0.5
            x = (S @ t) / np.where(ok, sc, 1); y = (S @ w) / np.where(ok, sc, 1)
            hit = ok & (np.abs(x) < lim) & (np.abs(y) < lim) & (out[:, j] == 0)
            out[hit, j] = cam + 1
    return out

def ffi_counts(tic, ra, dec, have):
    hits = ffi_sectors_geom(ra, dec, have)
    return {int(t): set(np.array(have)[row].tolist()) for t, row in zip(tic, hits) if row.any()}

def rerank():
    t0 = time.time()
    c = connect()
    have = sorted(int(k) for k in json.load(open(STATE / "sectors.json")))
    max_sector = have[-1]
    rows = c.execute("select tic, ra, dec, sectors, tmag, teff, rad, known_toi, priority from targets "
                     "where ra is not null and dec is not null").fetchall()
    tic = np.array([r[0] for r in rows], dtype=np.int64)
    ra = np.array([r[1] for r in rows], float); dec = np.array([r[2] for r in rows], float)
    s2 = [set(int(x) for x in (r[3] or "").split(",") if x) for r in rows]
    ffi = ffi_counts(tic, ra, dec, have)
    n2 = np.array([len(s) for s in s2], float)
    ntot = np.array([len(s | (ffi.get(int(t), set()) & set(have))) for s, t in zip(s2, tic)], float)
    neff = n2 + 0.7 * (ntot - n2)
    tmag = np.array([r[4] for r in rows], float)
    teff = np.array([r[5] if r[5] is not None else np.nan for r in rows], float)
    rad = np.array([r[6] if r[6] is not None else np.nan for r in rows], float)
    pri = priority(rad, rad, tmag, neff, teff, np.zeros(len(rows)), nsec_spoc=n2)
    pri[np.array([bool(r[7]) for r in rows])] *= 2.5
    pri[np.nan_to_num(rad) > 1.6] *= 0.3
    pri = np.nan_to_num(pri)
    try: c.execute("ALTER TABLE targets ADD COLUMN nsec_total INTEGER")
    except Exception: pass
    c.execute("BEGIN")
    c.executemany("UPDATE targets SET nsec_total=? WHERE tic=?",      # the order comes from vic/ranking.py (decision 0036)
                  list(zip(ntot.astype(int).tolist(), tic.tolist())))
    c.execute("COMMIT")
    old = np.array([r[8] or 0 for r in rows], float)
    q = np.array([1] * len(rows))
    print(f"re-ranked {len(rows)} stars in {time.time() - t0:.0f} s; median total sectors {np.median(ntot):.0f} "
          f"(2-min only {np.median(n2):.0f}); stars with >=10 total sectors: {(ntot >= 10).sum()}", flush=True)
    top_old = set(tic[np.argsort(-old)][:20000]); top_new = tic[np.argsort(-pri)][:20000]
    print(f"top-20000 overlap old vs new: {len(top_old & set(top_new))}; median total sectors in new top 20000: "
          f"{np.median(ntot[np.argsort(-pri)][:20000]):.0f}", flush=True)

if __name__ == "__main__":
    rerank()
