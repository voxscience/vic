"""Instrument-glitch veto (council improvement 3).

Spacecraft events (momentum dumps, scattered light, attitude tweaks) make many unrelated stars dip at the same
moment on the same camera (Guerrero et al. 2021; TESS Data Release Notes). Vic has searched tens of
thousands of stars, so it can map those moments empirically:

build():  every non-catalogue signal (WEAK, CANDIDATE periodic; SINGLE events) contributes its transit times,
          weighted so each signal counts once in total, to a histogram keyed by (sector, camera, 0.1-day bin).
          Cameras come from the pointing table (rank.cameras_geom); sector windows are the pointing table's
          mid-times +/- 13.7 d. A bin is flagged when its weight exceeds max(5 x the sector-camera median bin,
          median + 6 sqrt(median), 3 signals). Spacecraft-wide bins (all cameras summed) are flagged the same way.
          Output: state/glitch/glitch_map.json and state/glitch/glitch_bins.ecsv.
fraction(): share of a signal's in-sector transits that fall inside flagged windows (+/- half a duration).

The veto (review rule: fraction >= 0.5) is OFF until tools/gate.py shows it removes false alarms in inverted
and scrambled copies while losing under 1% of injected planets (decision log)."""
import json, numpy as np
from .config import STATE
from .db import connect

GL = STATE / "glitch"; BIN = 0.1; HALF = 13.7

_WIN = None
def _windows():
    global _WIN
    if _WIN is None:
        import tess_stars2px as tp
        pt = tp.TESS_Spacecraft_Pointing_Data()
        _WIN = {int(s): (m - 2457000 - HALF, m - 2457000 + HALF) for s, m in zip(pt.sectors, pt.midtimes)}
    return _WIN

def _times(kind, P, t0, lo, hi):
    if kind == "single":
        return np.array([t0]) if lo <= t0 <= hi else np.array([])
    k0, k1 = int(np.ceil((lo - t0) / P)), int(np.floor((hi - t0) / P))
    return t0 + P * np.arange(k0, k1 + 1) if k1 >= k0 else np.array([])

def build(max_sector=None):
    from .rank import cameras_geom
    c = connect(); GL.mkdir(parents=True, exist_ok=True)
    win = _windows(); secs = sorted(s for s in win if max_sector is None or s <= max_sector)
    rows = c.execute("SELECT s.tic, s.kind, s.period, s.t0, t.ra, t.dec FROM signals s JOIN targets t ON t.tic = s.tic "
                     "WHERE s.verdict IN ('WEAK','CANDIDATE','SINGLE') AND t.ra IS NOT NULL").fetchall()
    tics = sorted({r[0] for r in rows})
    pos = {r[0]: (r[4], r[5]) for r in rows}
    cams = cameras_geom(np.array([pos[t][0] for t in tics]), np.array([pos[t][1] for t in tics]), secs)
    camof = {t: cams[i] for i, t in enumerate(tics)}
    hist = {}
    for tic, kind, P, t0, _, _ in rows:
        t0 = t0 - 2457000
        ev = []
        for j, s in enumerate(secs):
            cam = int(camof[tic][j])
            if not cam: continue
            for t in _times(kind, P, t0, *win[s]):
                ev.append((s, cam, int((t - win[s][0]) // BIN)))
        if not ev: continue
        w = 1.0 / len(ev)
        for key in ev:
            hist[key] = hist.get(key, 0.0) + w
            sk = (key[0], 0, key[2]); hist[sk] = hist.get(sk, 0.0) + w
    flagged, table = [], []
    groups = {}
    for (s, cam, b), v in hist.items():
        groups.setdefault((s, cam), {})[b] = v
    nb = int(2 * HALF / BIN) + 1
    for (s, cam), bins in groups.items():
        vals = np.array([bins.get(b, 0.0) for b in range(nb)])
        med = float(np.median(vals))
        thr = max(5 * med, med + 6 * np.sqrt(max(med, 1e-9)), 3.0)
        for b in np.where(vals > thr)[0]:
            t_lo = float(win[s][0] + b * BIN)
            flagged.append(dict(sector=s, camera=cam, t_lo=t_lo, t_hi=t_lo + BIN, weight=float(vals[b]), median=med,
                                threshold=float(thr)))
        table.append((s, cam, med, float(vals.max()), int((vals > thr).sum())))
    out = dict(bin_days=BIN, n_signals=len(rows), n_stars=len(tics), flagged=flagged,
               rule="weight > max(5*median, median + 6*sqrt(median), 3)")
    (GL / "glitch_map.json").write_text(json.dumps(out, indent=1))
    with open(GL / "glitch_bins.ecsv", "w") as fh:
        fh.write("# %ECSV 1.0\n# ---\n# datatype:\n# - {name: sector, datatype: int64}\n# - {name: camera, datatype: int64}\n"
                 "# - {name: median_weight, datatype: float64}\n# - {name: max_weight, datatype: float64}\n"
                 "# - {name: n_flagged_bins, datatype: int64}\n# meta: {camera_0: spacecraft-wide sum}\nsector camera median_weight max_weight n_flagged_bins\n")
        for r in sorted(table): fh.write(f"{r[0]} {r[1]} {r[2]:.4f} {r[3]:.4f} {r[4]}\n")
    return out

_MAP = None
def _load():
    global _MAP
    if _MAP is None:
        p = GL / "glitch_map.json"
        _MAP = json.load(open(p))["flagged"] if p.exists() else []
    return _MAP

def fraction(ra, dec, P, t0_bjd, dur_h, sectors=None, leave_one_out=False):
    """Share of a signal's transits that fall in flagged windows.
    sectors: sectors with data for this star; if None, every sector whose camera footprint covers the star.
    leave_one_out: for signals that were themselves used to build the map, a window counts only if it would still
    be flagged without this signal's own contribution (1 / its number of transits)."""
    from .rank import cameras_geom
    fl = _load()
    if not fl: return 0.0
    win = _windows(); kind = "periodic" if P else "single"
    secs = [s for s in (sorted(sectors) if sectors else sorted(win)) if s in win]
    cams = cameras_geom(np.array([ra]), np.array([dec]), secs)[0]
    t0 = t0_bjd - 2457000
    ev = [(s, int(cams[j]), t) for j, s in enumerate(secs) if cams[j] or sectors
          for t in _times(kind, P, t0, *win[s])]
    if not ev: return 0.0
    own = 1.0 / len(ev) if leave_one_out else 0.0
    hit = 0
    for s, cam, t in ev:
        for f in fl:
            if f["sector"] != s or f["camera"] not in (0, cam): continue
            if f["t_lo"] - dur_h / 48 <= t <= f["t_hi"] + dur_h / 48 and f["weight"] - own > f.get("threshold", 3.0):
                hit += 1; break
    return hit / len(ev)
