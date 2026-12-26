"""Find and download TESS light curves into memory (nothing is written to disk).

For each star: every SPOC 2-minute light curve, plus TESS-SPOC full-frame-image light
curves for sectors with no 2-minute data (this lengthens the baseline beyond what the
official per-star searches combined)."""
import os, io, time, warnings, numpy as np, requests
from astropy.io import fits
from concurrent.futures import ThreadPoolExecutor

warnings.filterwarnings("ignore")
DL = "https://mast.stsci.edu/api/v0.1/Download/file?uri="
_session = requests.Session()
_session.headers["User-Agent"] = "vic-pipeline/1.0 (+https://github.com/voxscience/vic)"

def products(tics):
    """Map tic -> list of (sector, kind, dataURI)."""
    from astroquery.mast import Observations, conf
    conf.timeout = 300
    names = [str(t) for t in tics]
    for attempt in range(5):
        try:
            obs = Observations.query_criteria(target_name=names, dataproduct_type="timeseries",
                                              provenance_name=["SPOC", "TESS-SPOC"])
            if len(obs) == 0:
                return {t: [] for t in tics}
            prods = Observations.get_product_list(obs)
            break
        except Exception as e:
            print("MAST query retry", e, flush=True); time.sleep(15 * (attempt + 1))
    else:
        raise RuntimeError("MAST query failed")
    seq = {str(o["obsid"]): (int(o["sequence_number"]), str(o["provenance_name"]), str(o["target_name"]))
           for o in obs}
    out = {t: {} for t in tics}
    for p in prods:
        fn = str(p["productFilename"])
        if not fn.endswith("lc.fits") or "fast-lc" in fn:
            continue
        key = seq.get(str(p["obsID"])) or seq.get(str(p["parent_obsid"]))
        if not key:
            continue
        sector, prov, name = key
        try:
            tic = int(name)
        except ValueError:
            continue
        if tic not in out:
            continue
        kind = "2min" if prov == "SPOC" else "ffi"
        cur = out[tic].get(sector)
        if cur is None or (cur[0] == "ffi" and kind == "2min"):
            out[tic][sector] = (kind, str(p["dataURI"]))
    return {t: sorted((s, k, u) for s, (k, u) in v.items()) for t, v in out.items()}

_SECTORS = None

def _ffi_sectors(tic, ra, dec):
    try:
        import tess_stars2px as tp
        res = tp.tess_stars2px_function_entry([tic], [ra], [dec])
        return sorted(set(int(s) for s in res[3] if s > 0))
    except Exception:
        return []

def plan(tic, ra, dec, sectors2):
    """Light-curve URLs for one star: SPOC 2-min where it exists, TESS-SPOC FFI elsewhere."""
    global _SECTORS
    if _SECTORS is None:
        import json
        from .config import STATE
        _SECTORS = {int(k): v for k, v in json.loads((STATE / "sectors.json").read_text()).items()}
    two = [int(s) for s in (sectors2 or "").split(",") if s]
    out = []
    for s in two:
        k = _SECTORS.get(s)
        if k:
            out.append((s, "2min", f"mast:TESS/product/tess{k['ts']}-s{s:04d}-{tic:016d}-{k['scid']}-s_lc.fits"))
    if ra is not None and dec is not None:
        p = f"{tic:016d}"
        for s in _ffi_sectors(tic, ra, dec):
            if s not in two and s <= max(_SECTORS):
                out.append((s, "ffi", f"https://archive.stsci.edu/hlsps/tess-spoc/s{s:04d}/target/{p[0:4]}/{p[4:8]}/{p[8:12]}/{p[12:16]}/"
                                      f"hlsp_tess-spoc_tess_phot_{p}-s{s:04d}_tess_v1_lc.fits"))
    return out

def _cache_path(url):
    """Trials only: with VIC_FILE_CACHE set, archive files are kept on disk, so gates do not download the same stars again."""
    import hashlib, os, pathlib
    d = os.environ.get("VIC_FILE_CACHE")
    return pathlib.Path(d) / hashlib.sha256(url.encode()).hexdigest()[:2] / hashlib.sha256(url.encode()).hexdigest() if d else None

def _cache_write(box, data):
    import os, shutil, threading
    from .config import DISK_FLOOR
    box.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(box.parent).free < 4 * DISK_FLOOR: return
    tmp = box.with_suffix(f".{os.getpid()}.{threading.get_ident()}"); tmp.write_bytes(data); os.replace(tmp, box)

def _get(uri, strict=False):
    """File contents, or None if the file does not exist (404). strict: raise NetworkError when the archive could not
    be read, so an outage is never mistaken for a star without data (v2 marked such stars NODATA)."""
    url = uri if uri.startswith("http") else DL + uri
    why = ""; box = _cache_path(url)
    if box is not None and box.exists(): return box.read_bytes() or None
    for attempt in range(4):
        try:
            r = _session.get(url, timeout=(10, 120))      # some archive addresses never answer: without the 10 s a connection hung for 130 s
            if r.status_code == 200 and r.content[:6] == b"SIMPLE":
                if box is not None and not os.environ.get("VIC_FILE_CACHE_RO"): _cache_write(box, r.content)   # RO: trials read, never fill
                return r.content
            if r.status_code == 404:
                if box is not None: _cache_write(box, b"")
                return None
            why = f"HTTP {r.status_code}, {len(r.content)} bytes"
        except Exception as e:
            why = type(e).__name__
        time.sleep(3 * (attempt + 1))
    if strict:
        from .ops.store import NetworkError
        raise NetworkError(f"download failed ({why}): {url.split('/')[2]} {url[-60:]}")
    return None

def good_quality(q):
    from .config import SWITCHES
    return (q & 17087) == 0 if SWITCHES.get("quality_17087") else q == 0

def read(blob, sector, kind):
    with fits.open(io.BytesIO(blob), memmap=False) as h:
        d = h[1].data; hd = h[0].header
        t = np.asarray(d["TIME"], float)
        f = np.asarray(d["PDCSAP_FLUX"], float)
        e = np.asarray(d["PDCSAP_FLUX_ERR"], float)
        q = np.asarray(d["QUALITY"], int)
        cx = np.asarray(d["MOM_CENTR1"], float) if "MOM_CENTR1" in d.names else np.full_like(t, np.nan)
        cy = np.asarray(d["MOM_CENTR2"], float) if "MOM_CENTR2" in d.names else np.full_like(t, np.nan)
        meta = dict(teff=hd.get("TEFF"), rad=hd.get("RADIUS"), tmag=hd.get("TESSMAG"),
                    crowd=h[1].header.get("CROWDSAP"), camera=hd.get("CAMERA"), ccd=hd.get("CCD"))
    ok = np.isfinite(t) & np.isfinite(f) & np.isfinite(e) & good_quality(q) & (f > 0)
    if ok.sum() < 100:
        return None
    t, f, e, cx, cy = t[ok], f[ok], e[ok], cx[ok], cy[ok]
    med = np.median(f)
    return dict(t=t, f=f / med, e=e / med, cx=cx - np.nanmedian(cx), cy=cy - np.nanmedian(cy),
                sector=np.full(len(t), sector, np.int16), meta=meta, kind=kind)

def download_star(tic, plist, pool, strict=True):
    return assemble(fetch_blobs(plist, pool, strict))

def fetch_blobs(plist, pool, strict=True):
    """The archive files of one star (I/O only; threads)."""
    return list(pool.map(lambda x: (x[0], x[1], _get(x[2], strict)), plist))

def assemble(blobs):
    """Parse the files and join the sectors (CPU; safe to run in another process)."""
    parts, meta = [], {}
    for sector, kind, blob in blobs:
        if blob is None:
            continue
        p = read(blob, sector, kind)
        if p is not None:
            parts.append(p); meta = meta or p["meta"]
    if not parts:
        return None
    cat = {k: np.concatenate([p[k] for p in parts]) for k in ("t", "f", "e", "cx", "cy", "sector")}
    order = np.argsort(cat["t"])
    cat = {k: v[order] for k, v in cat.items()}
    cat["meta"] = meta
    # camera/CCD per sector from each file's primary header (used by the instrument-glitch veto)
    cat["camccd"] = {int(p["sector"][0]): (p["meta"].get("camera"), p["meta"].get("ccd")) for p in parts}
    cat["n2min"] = sum(p["kind"] == "2min" for p in parts)
    cat["nffi"] = sum(p["kind"] == "ffi" for p in parts)
    return cat
