"""Difference images from full-frame-image cutouts (decision 0016; shadow only: nothing reads the verdict yet).

For each of the 5 most recent sectors with usable transits: TESScut 21 x 21 px; per transit the mean out-of-transit minus
the mean in-transit image (method of Bryson et al. 2013 and transit-diffImage), averaged over the clean transits; the TESS
PRF fitted to the average. The sector with the best fit quality decides.
  OFF_TARGET    offset > 15", quality >= 0.7
  ON_TARGET     offset <= 15", quality >= 0.7
  INCONCLUSIVE  no sector with quality >= 0.7: the dimming is too faint for one pixel-level position
Also measured: core against halo (SPOC ghost diagnostic: a signal not stronger in the core than in the halo is scattered
light) and the depth in a 3 x 3 aperture against the ring around it, each corrected for the PRF. Quality is the
correlation of the fitted PRF with the difference image, as in transit-diffImage. Its limit of 0.3 let 25% of on-target
injections through as off target, so the limit here is 0.7, chosen in docs/ops/ffi_validation.md. An off-target verdict also
needs the target itself to stay constant when both sources are fitted together."""
import io, json, re, sys, time, zipfile, warnings, numpy as np
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
from .config import STATE
from .db import connect, now
from .ops.store import NetworkError

CUT = "https://mast.stsci.edu/tesscut/api/v0.1/astrocut?ra={ra}&dec={dec}&y={n}&x={n}&sector={s}&product=SPOC"
PRFS = "https://archive.stsci.edu/missions/tess/models/prf_fitsfiles/start_s{set:04d}/cam{cam}_ccd{ccd}/"
ROWS, COLS = np.array([1, 513, 1025, 1536, 2048]), np.array([45, 557, 1069, 1580, 2092])
N, PIX, MAX_SECTORS, OFFSET_MAX, QUALITY_MIN, SNR_MIN, WINDOW = 21, 21.0, 5, 15.0, 0.7, 0.0, 5

def _http(url, tries=4):
    """Body, or None when the archive says there is nothing there (404). Outages raise NetworkError."""
    from .fetch import _session
    why = ""
    for i in range(tries):
        try:
            r = _session.get(url, timeout=300)
            if r.status_code == 200: return r.content
            if r.status_code == 404: return None
            why = f"HTTP {r.status_code}"
        except Exception as e: why = type(e).__name__
        time.sleep(5 * (i + 1))
    raise NetworkError(f"download failed ({why}): {url[:110]}")

# ---------- PRF ----------
_prf = {}
def prf_cube(sector, cam, ccd):
    """The 25 measured PRFs of one CCD (sectors 1-3 and 4+ have their own set), kept in state/prf."""
    k = (1 if sector < 4 else 4, cam, ccd)
    if k not in _prf:
        p = STATE / "prf" / f"s{k[0]}_cam{cam}_ccd{ccd}.npz"
        if not p.exists():
            base = PRFS.format(set=k[0], cam=cam, ccd=ccd); names = set(re.findall(rb"tess\d+-prf-[\w-]+\.fits", _http(base) or b""))
            cube = np.zeros((5, 5, 117, 117))
            def one(a):
                i, j = a; n = [x.decode() for x in names if x.endswith(b"row%04d-col%04d.fits" % (ROWS[i], COLS[j]))]
                with fits.open(io.BytesIO(_http(base + n[0]))) as h: cube[i, j] = h[0].data
            with ThreadPoolExecutor(5) as ex: list(ex.map(one, [(i, j) for i in range(5) for j in range(5)]))
            p.parent.mkdir(parents=True, exist_ok=True); np.savez_compressed(p, cube=cube)
        _prf[k] = np.load(p)["cube"]
    return _prf[k]

class Prf:
    """PRF at one CCD position (bilinear between the four nearest measured ones), in cutout pixels: pixel i has its centre at i."""
    def __init__(self, sector, cam, ccd, col, row):
        from scipy.interpolate import RectBivariateSpline
        c = prf_cube(sector, cam, ccd)
        def w(g, v): i = int(np.clip(np.searchsorted(g, v) - 1, 0, 3)); return i, float(np.clip((v - g[i]) / (g[i + 1] - g[i]), 0, 1))
        (i, a), (j, b) = w(ROWS, row), w(COLS, col)
        z = (1 - a) * ((1 - b) * c[i, j] + b * c[i, j + 1]) + a * ((1 - b) * c[i + 1, j] + b * c[i + 1, j + 1])
        g = (np.arange(117) - 58) / 9.0; self.f = RectBivariateSpline(g, g, z / z.sum() * 81)
    def __call__(self, x, y, shape=(N, N)):
        dy, dx = np.arange(shape[0]) - y, np.arange(shape[1]) - x
        z = self.f(dy, dx); z[np.abs(dy) > 6.4] = 0; z[:, np.abs(dx) > 6.4] = 0
        return np.clip(z, 0, None)

def fit_prf(img, prf, x0, y0, err=None, half=WINDOW):
    """Position, flux, background and quality of the best single PRF within `half` pixels of (x0, y0). Flux and background are
    solved exactly at each position. The window matters: over the whole 21 x 21 px the fit locks onto unrelated variable
    stars 100-250" away (12 of 39 injections in the first validation)."""
    from scipy.optimize import minimize
    cx, cy = int(round(x0)), int(round(y0)); ya, yb, xa, xb = max(cy - half, 0), min(cy + half + 1, img.shape[0]), max(cx - half, 0), min(cx + half + 1, img.shape[1])
    w = img[ya:yb, xa:xb]; one = np.ones(w.size); y = w.ravel(); lim = half - 0.5
    def solve(p):
        A = np.c_[prf(p[0] - xa, p[1] - ya, w.shape).ravel(), one]; s, *_ = np.linalg.lstsq(A, y, rcond=None)
        if s[0] <= 0: s = np.array([0.0, y.mean()])
        return s, float(((A @ s - y) ** 2).sum())
    py, px = np.unravel_index(np.argmax(w), w.shape); best = None
    for seed in ((x0, y0), (float(np.clip(px + xa, x0 - lim + .5, x0 + lim - .5)), float(np.clip(py + ya, y0 - lim + .5, y0 + lim - .5)))):
        r = minimize(lambda p: solve(p)[1] if abs(p[0] - x0) < lim and abs(p[1] - y0) < lim else 1e99, seed, method="Nelder-Mead",
                     options=dict(xatol=0.005, fatol=1e-6 * max(y.var() * y.size, 1e-12), initial_simplex=np.array(seed) + [[0, 0], [0.7, 0], [0, 0.7]]))
        if best is None or r.fun < best.fun: best = r
    s, _ = solve(best.x); g = prf(best.x[0] - xa, best.x[1] - ya, w.shape); m = s[0] * g.ravel()
    q = float(np.corrcoef(m, y)[0, 1]) if s[0] > 0 and y.std() > 0 else 0.0
    e = np.inf if err is None else float(np.sqrt((g ** 2 * err[ya:yb, xa:xb] ** 2).sum()) / (g ** 2).sum())
    return dict(x=float(best.x[0]), y=float(best.x[1]), flux=float(s[0]), bg=float(s[1]), quality=q, fit_snr=float(s[0] / e) if e > 0 else 0.0)

# ---------- pixels ----------
def cutout(ra, dec, sector):
    """dict(t (BJD - 2457000 at the target), F, q, x, y, cam, ccd, col, row) or None if the star is not on silicon."""
    from astropy.coordinates import EarthLocation, SkyCoord
    from astropy.time import Time
    from astropy.wcs import WCS
    b = _http(CUT.format(ra=ra, dec=dec, n=N, s=sector))
    if not b or b[:2] != b"PK": return None
    z = zipfile.ZipFile(io.BytesIO(b)); names = [n for n in z.namelist() if n.endswith(".fits")]
    if not names: return None
    with fits.open(io.BytesIO(z.read(names[0])), memmap=False) as h, warnings.catch_warnings():
        warnings.simplefilter("ignore"); d = h[1].data
        t = np.asarray(d["TIME"], float) - np.asarray(d["TIMECORR"], float); F = np.asarray(d["FLUX"], float); q = np.asarray(d["QUALITY"], int)
        x, y = WCS(h[2].header).celestial.world_to_pixel_values(ra, dec)
        out = dict(cam=int(h[0].header["CAMERA"]), ccd=int(h[0].header["CCD"]), x=float(x), y=float(y),
                   col=float(h[1].header.get("1CRV4P", 1000)) + float(x), row=float(h[1].header.get("2CRV4P", 1000)) + float(y),
                   cd=(3600.0 * WCS(h[2].header).celestial.pixel_scale_matrix).tolist())
    ok = np.isfinite(t) & np.all(np.isfinite(F.reshape(len(F), -1)), axis=1) & (F.reshape(len(F), -1).sum(1) != 0)
    t, F, q = t[ok], F[ok], q[ok]
    if len(t) < 50: return None
    tt = Time(t + 2457000, format="jd", scale="tdb", location=EarthLocation.from_geocentric(0, 0, 0, unit="m"))   # TESS is within 1.3 s of the Earth
    return dict(out, t=t + tt.light_travel_time(SkyCoord(ra, dec, unit="deg"), ephemeris="builtin").to_value("day"), F=F, q=q)

def diff(cut, P, t0, T14, others=(), bad_allowed=0, keep=0.8):
    """Average difference image (out minus in) over the cleanest transits, its noise, and the mean out-of-transit image.
    others: (P, t0, T14) of other signals of the star; their transits count as bad cadences."""
    t, F = cut["t"], cut["F"]; bad = cut["q"] != 0; dt = float(np.median(np.diff(t)))
    for p, e, d in others: bad = bad | (np.abs(((t - e) / p + 0.5) % 1 - 0.5) * p < d / 2)
    half = max(0.45 * T14, 0.51 * dt); off = T14 + dt; L = []
    for k in np.unique(np.round((t - t0) / P)):
        x = np.abs(t - t0 - k * P); inn, out = x < half, (x > off - half) & (x < off + half)
        need = np.floor(keep * max(np.floor(2 * half / dt), 1))
        nb = int((bad & (inn | out)).sum() + max(need - inn.sum(), 0) + max(2 * need - out.sum(), 0)); inn &= ~bad; out &= ~bad
        left, right = out & (t < t0 + k * P), out & (t > t0 + k * P)
        if inn.sum() < 1 or left.sum() < 1 or right.sum() < 1: continue          # both sides, so that a background slope cancels
        o = (F[left].mean(0) + F[right].mean(0)) / 2
        v = (F[left].var(0) * left.sum() + F[right].var(0) * right.sum()) / max(left.sum() + right.sum() - 2, 1)
        L.append((nb, o - F[inn].mean(0), v * (1 / inn.sum() + 0.25 / left.sum() + 0.25 / right.sum()), o))
    if not L: return None
    lim = max(bad_allowed, min(x[0] for x in L)); use = [x for x in L if x[0] <= lim]; n = len(use)
    return dict(dif=sum(x[1] for x in use) / n, err=np.sqrt(sum(x[2] for x in use)) / n, oot=sum(x[3] for x in use) / n, n=n, n_bad=lim)

def target_share(im, prf, x, y, fx, fy, expect, half=WINDOW):
    """Dimming at the target itself, as a share of what the signal's depth predicts, when the target and the source found at
    (fx, fy) are fitted together. About 1: the target dims, whatever else varies nearby. About 0: it does not. (share, error)"""
    cx, cy = int(round(x)), int(round(y)); sh = im["dif"].shape; sl = (slice(max(cy - half, 0), min(cy + half + 1, sh[0])), slice(max(cx - half, 0), min(cx + half + 1, sh[1])))
    d, e = im["dif"][sl].ravel(), im["err"][sl].ravel(); A = np.c_[prf(x, y, sh)[sl].ravel(), prf(fx, fy, sh)[sl].ravel(), np.ones(d.size)]
    p, *_ = np.linalg.lstsq(A, d, rcond=None); Q = np.linalg.pinv(A); res = np.std(d - A @ p)
    return float(p[0] / expect), float(np.sqrt((Q[0] ** 2 * (e ** 2 + res ** 2)).sum()) / expect)

def expected_flux(depth, tmag): return depth * 15000 * 10 ** (-0.4 * (tmag - 10))      # electrons per second, TESS band

def measure(x, y, im, prf, expect=None):
    """One sector's difference image against a target at pixel (x, y). expect: flux deficit the signal's depth predicts."""
    f = fit_prf(im["dif"], prf, x, y, im["err"]); yy, xx = np.indices(im["dif"].shape)
    r = np.maximum(np.abs(xx - round(x)), np.abs(yy - round(y))); m = prf(x, y, im["dif"].shape)
    d, e = im["dif"] - f["bg"], im["err"]; core, ring, halo = r <= 1, r == 2, (r >= 3) & (r <= 5)
    stat = lambda a: float(d[a].sum() / max(np.sqrt((e[a] ** 2).sum()), 1e-9)); dep = lambda a: (d[a].sum() / m[a].sum(), np.sqrt((e[a] ** 2).sum()) / m[a].sum())
    (a, ea), (b, eb) = dep(core), dep(ring); snr = np.where(r > WINDOW, d / np.maximum(e, 1e-9), 0)
    share, se = target_share(im, prf, x, y, f["x"], f["y"], expect) if expect and np.hypot(f["x"] - x, f["y"] - y) * PIX > OFFSET_MAX else (None, None)
    return dict(share=share, share_err=se, offset_arcsec=float(np.hypot(f["x"] - x, f["y"] - y) * PIX), dx=f["x"] - x, dy=f["y"] - y, quality=f["quality"], fit_snr=f["fit_snr"],
                flux=f["flux"], core_sig=stat(core), halo_sig=stat(halo), halo_ratio=stat(core) / stat(halo) if stat(halo) > 0 else None,
                aperture_sig=float((b - a) / np.hypot(ea, eb)), far_sig=float(snr.max()), far_dx=float(np.unravel_index(snr.argmax(), snr.shape)[1] - x), far_dy=float(np.unravel_index(snr.argmax(), snr.shape)[0] - y), n_transits=im["n"], n_bad=im["n_bad"])

def call(r, q=None, snr=None):
    """One sector's vote: ON_TARGET, OFF_TARGET or None. Off target needs the target itself to stay constant."""
    if r["quality"] < (QUALITY_MIN if q is None else q) or r["fit_snr"] < (SNR_MIN if snr is None else snr): return None
    if r["offset_arcsec"] <= OFFSET_MAX: return "ON_TARGET"
    if r.get("share") is None: return "OFF_TARGET"
    return "OFF_TARGET" if r["share"] + r["share_err"] < 0.5 else None

def far_source(rows, limit=10.0):
    """A source outside the fit window that dims with the signal in at least two sectors, at the same place (TIC 470984719:
    a brighter star 130" away). A warning for a person, not a verdict: a variable star can do this by chance."""
    L = [r for r in rows if r.get("far_sig", 0) > limit]
    return any(np.hypot(a["far_dx"] - b["far_dx"], a["far_dy"] - b["far_dy"]) <= 1.5 for i, a in enumerate(L) for b in L[i + 1:])

def verdict(rows, q=None, snr=None):
    """The decisive sector with the best PRF fit counts."""
    if not rows: return dict(verdict="NO_DATA", best=None, ghost=None, far=False)
    v = [(r["quality"], i, call(r, q, snr)) for i, r in enumerate(rows) if call(r, q, snr)]
    b = rows[max(v)[1]] if v else max(rows, key=lambda r: r["quality"])
    return dict(verdict=max(v)[2] if v else "INCONCLUSIVE", best=b, far=far_source(rows), ghost=bool(b["core_sig"] > 3 and b["halo_ratio"] is not None and b["halo_ratio"] < 1))

def visible_sectors(tic, ra, dec):
    from .fetch import _ffi_sectors
    have = json.loads((STATE / "sectors.json").read_text()); return [s for s in _ffi_sectors(tic, ra, dec) if s <= max(map(int, have))]

def add_transit(c, prf, P, t0, T14, depth, tmag):
    """Test: a box transit at the target's own position, for a star of that TESS magnitude (15000 e/s at 10)."""
    inn = np.abs(((c["t"] - t0) / P + 0.5) % 1 - 0.5) * P < T14 / 2; F = c["F"].copy()
    F[inn] -= expected_flux(depth, tmag) * prf(c["x"], c["y"], F.shape[1:]); return dict(c, F=F)

def tpf(url):
    """The same dict as cutout(), from a 2-minute target pixel file (times are already corrected to the target)."""
    from astropy.wcs import WCS
    from .fetch import DL
    b = _http(DL + url)
    if not b: return None
    with fits.open(io.BytesIO(b), memmap=False) as h, warnings.catch_warnings():
        warnings.simplefilter("ignore"); d = h[1].data; t = np.asarray(d["TIME"], float); F = np.asarray(d["FLUX"], float); q = np.asarray(d["QUALITY"], int)
        x, y = WCS(h[2].header).celestial.world_to_pixel_values(float(h[0].header["RA_OBJ"]), float(h[0].header["DEC_OBJ"]))
        hd = h[1].header; out = dict(cam=int(h[0].header["CAMERA"]), ccd=int(h[0].header["CCD"]), x=float(x), y=float(y), col=float(hd.get("1CRV4P", 1000)) + float(x), row=float(hd.get("2CRV4P", 1000)) + float(y))
    F = np.where(np.all(~np.isfinite(F), axis=0), 0.0, F); ok = np.isfinite(t) & np.all(np.isfinite(F.reshape(len(F), -1)), axis=1)
    return dict(out, t=t[ok], F=F[ok], q=q[ok]) if ok.sum() > 50 else None

def sector_row(s, c, P, t0, T14, others=(), images=None, expect=None):
    im = diff(c, P, t0, T14, others)
    if im is None: return None
    if images is not None: images[s] = dict(dif=im["dif"], err=im["err"], oot=im["oot"], meta=np.array([c[k] for k in ("x", "y", "cam", "ccd", "col", "row")] + [im["n"], im["n_bad"]], float))
    return dict(sector=s, cd=c.get("cd"), **measure(c["x"], c["y"], im, Prf(s, c["cam"], c["ccd"], c["col"], c["row"]), expect))


def combined_position(rows, q=None, snr=None):
    """Source position of the dimming from all sectors whose PRF fit passes the quality and SNR limits, in the sky frame
    (arcsec east, north of the target): each sector's fitted pixel offset is turned to the sky with that cutout's own WCS (sectors
    on different cameras point their pixel axes differently: L31), then averaged. The 1-sigma error per axis is the sector-to-sector
    scatter / sqrt(n) (Bryson et al. 2013 sec. 5 combine per-quarter offsets; with no per-sector fit error, the scatter is the
    measured error). Needs >= 2 such sectors; None otherwise."""
    use = [r for r in rows if r.get("cd") and r["quality"] >= (QUALITY_MIN if q is None else q) and r["fit_snr"] >= (SNR_MIN if snr is None else snr)]
    qlim = QUALITY_MIN if q is None else q
    if len(use) < 2 and q is None:
        # fallback for a position only (never a verdict): sectors with fit quality >= 0.5; the scatter error grows with them
        use = [r for r in rows if r.get("cd") and r["quality"] >= 0.5 and r["fit_snr"] >= (SNR_MIN if snr is None else snr)]; qlim = 0.5
    if len(use) < 2: return None
    en = np.array([np.asarray(r["cd"], float) @ np.array([r["dx"], r["dy"]], float) for r in use])
    m, e = en.mean(axis=0), en.std(axis=0, ddof=1) / np.sqrt(len(use))
    e = np.maximum(e, 1.0)          # floor 1" (0.05 px), chosen so two agreeing sectors cannot claim sub-arcsecond precision (project choice)
    off = float(np.hypot(*m)); sig = float(off / np.hypot(*(e * m / max(off, 1e-9)))) if off > 0 else 0.0
    return dict(east_arcsec=round(float(m[0]), 2), north_arcsec=round(float(m[1]), 2), err_east=round(float(e[0]), 2), err_north=round(float(e[1]), 2),
                offset_arcsec=round(off, 2), offset_sigma=round(sig, 2), n_sectors=len(use), sectors=[r["sector"] for r in use], quality_min=qlim)

def run(tic, ra, dec, P, t0, T14, others=(), sectors=None, n_sectors=MAX_SECTORS, images=None, expect=None):
    """t0 in BJD - 2457000, T14 in days. images: dict that receives each sector's images."""
    rows, tried, t1 = [], [], time.time()
    for s in sorted(sectors or visible_sectors(tic, ra, dec), reverse=True):
        if len(rows) >= n_sectors or len(tried) >= 3 * n_sectors: break
        tried.append(s); c = cutout(ra, dec, s); r = c and sector_row(s, c, P, t0, T14, others, images, expect)
        if r: rows.append(r)
    return dict(verdict(rows), sectors=rows, combined=combined_position(rows), tried=tried, seconds=round(time.time() - t1, 1))

# ---------- SPOC DV ----------
def parse_dv(b, P, name="", tol=0.003):
    """Multi-sector centroid offsets of the TCEs at this period in one SPOC report (dvr.xml)."""
    import xml.etree.ElementTree as ET
    out = []
    root = ET.fromstring(b); tag = lambda e: e.tag.rsplit("}", 1)[-1]; find = lambda e, n: [x for x in e.iter() if tag(x) == n]
    for pl in find(root, "planetResults"):
        fitp = {x.get("name"): x.get("value") for x in find(pl, "modelParameter")}
        try: p = float(fitp["orbitalPeriodDays"])
        except (KeyError, TypeError, ValueError): continue
        if not any(abs(P / p / n - 1) < tol for n in (0.5, 1, 2)): continue
        for block, ref in (("msTicCentroidOffsets", "TIC"), ("msControlCentroidOffsets", "out of transit")):
            for o in (y for x in find(pl, block) for y in find(x, "meanSkyOffset")):
                v, e = float(o.get("value")), float(o.get("uncertainty"))
                if e > 0: out.append(dict(file=name, period=p, reference=ref, offset_arcsec=round(v, 2), err_arcsec=round(e, 2),
                                          significant=bool(v > 7.5 and v > 3 * e)))
    return out

def spoc_dv(tic, P, reports=3):
    """Centroid offsets that SPOC Data Validation reports for a TCE at this period, from its latest reports. Below 7.5" they
    are not significant."""
    from astroquery.mast import Observations
    from .fetch import DL
    try: obs = Observations.query_criteria(target_name=str(tic), dataproduct_type="timeseries", provenance_name="SPOC"); prods = Observations.get_product_list(obs) if len(obs) else []
    except Exception as e: raise NetworkError(f"MAST query failed: {type(e).__name__}")
    out = []
    for u in sorted({str(p["dataURI"]) for p in prods if str(p["productFilename"]).endswith("_dvr.xml")})[-reports:]:
        b = _http(DL + u)
        if not b: continue
        out += parse_dv(b, P, u.rsplit("/", 1)[-1])
    return out

# ---------- shadow worker ----------
def same_period(p, P, tol=3e-3):
    """A re-detection of the signal itself, or a 1/2, 2x, 1/3, 3x alias. Masking it as another planet removes the signal's own
    transits (decision 0042: the three SILVER lacking only A2 were NO_DATA for this reason)."""
    return any(abs(p * a / (P * b) - 1) < tol for a in (1, 2, 3) for b in (1, 2, 3))

def pending(c, limit):
    """CANDIDATEs the review did not reject (or has not reached), best first, that have no difference image yet."""
    return c.execute("SELECT s.id, s.tic, t.ra, t.dec, s.period, s.t0, s.dur_h, coalesce(t.sectors, ''), r.status, s.depth_ppm, t.tmag FROM signals s JOIN targets t ON t.tic=s.tic "
                     "LEFT JOIN reviews r ON r.signal_id=s.id WHERE s.verdict='CANDIDATE' AND s.period > 0 AND coalesce(r.status, '') NOT IN ('REJECTED', 'DEMOTED') "
                     "AND NOT EXISTS (SELECT 1 FROM ffi_diff f WHERE f.signal_id=s.id AND f.source='signal') "
                     "ORDER BY (coalesce(t.sectors, '')='') DESC, r.status IS NULL, s.snr DESC LIMIT ?", (limit,)).fetchall()

def save(c, sid, tic, source, r, dv=None, run_id=None):
    b = r["best"] or {}; off = [x["offset_arcsec"] for x in dv or [] if x["reference"] == "TIC"]
    c.execute("INSERT INTO ffi_diff(signal_id, tic, source, verdict, offset_arcsec, quality, sector, n_sectors, halo_ratio, aperture_sig, spoc_offset_arcsec, detail, seconds, utc, run_id) "
              "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (sid, tic, source, r["verdict"], b.get("offset_arcsec"), b.get("quality"), b.get("sector"), len(r["sectors"]), b.get("halo_ratio"),
              b.get("aperture_sig"), off[-1] if off else None, json.dumps(dict(sectors=r["sectors"], ghost=r.get("ghost"), far=r.get("far"), dv=dv), default=float), r["seconds"], now(), run_id))

def shadow(limit=20, run_id=None, beat=lambda *a, **k: None, stopping=lambda: False):
    c = connect(); n = 0
    for sid, tic, ra, dec, P, t0, dur, two, st, dep, tm in pending(c, limit):
        if stopping(): break
        beat(f"difference images TIC {tic}", force=True)
        oth = [(p, e - 2457000, d / 24) for p, e, d in c.execute("SELECT period, t0, dur_h FROM signals WHERE tic=? AND id<>? AND period > 0 AND verdict IS NOT 'SUPERSEDED'", (tic, sid))
               if not same_period(p, P)]
        r = run(tic, ra, dec, P, t0 - 2457000, dur / 24, oth, expect=expected_flux(dep / 1e6, tm) if dep and tm else None); dv = spoc_dv(tic, P) if two else None
        save(c, sid, tic, "signal", r, dv, run_id); n += 1
        b = r["best"] or {}; print(f"TIC {tic} P={P:.4f} {r['verdict']} offset={b.get('offset_arcsec', float('nan')):.1f}\" quality={b.get('quality', float('nan')):.2f} {r['seconds']} s", flush=True)
    return n

if __name__ == "__main__":
    shadow(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
