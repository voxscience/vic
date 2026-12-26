"""TRICERATOPS false-positive probabilities for the package items (run with .venv-tri, Python 3.11).
Usage: .venv-tri\\Scripts\\python.exe tools\\fpp.py <item folder> <TIC> [contrast file] [filter] [runs]"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, io, json, time, hashlib, pathlib, warnings, gc
import socket
# 2026-12-23: TRICERATOPS runs hung for 30 min at 0% CPU on an open connection to MAST (calibrations 0058/0062: 6 INCOMPLETE). Libraries
# that pass no timeout (TESScut via lightkurve/astroquery, catalogue queries) inherit this one, so a stalled read raises and the
# existing retry loops (init(), skipped-sector retry) take over instead of waiting for the 30-min kill.
socket.setdefaulttimeout(300)
warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg")             # plot_fits must not need a display
import numpy as np, pandas as pd, requests, os
TAG = ("_" + os.environ["FPP_TAG"]) if os.environ.get("FPP_TAG") else ""
from astropy.io import fits

SAMPLES = (1_000_000, 300_000, 100_000, 30_000)      # tried in this order when memory runs out; the number used is stored with the result

BG = ("DTP", "DEB", "DEBx2P", "BTP", "BEB", "BEBx2P")


def check_probs(pr, run):
    """L61: reject a TRICERATOPS scenario table that is degenerate (blank names, uniform or non-finite probabilities) or lacks the
    background scenarios; return the summed background-scenario probability."""
    names = [str(x).strip() for x in pr["scenario"]]; pv = np.asarray(pr["prob"], float)
    if not names or not all(n and n != "nan" for n in names) or not np.all(np.isfinite(pv)) or np.ptp(pv) == 0:
        raise SystemExit(f"ABORT: degenerate TRICERATOPS output in run {run} (blank scenario names or uniform/non-finite probabilities)")
    if not any(n in BG for n in names):
        raise SystemExit(f"ABORT: run {run} has no background scenarios although a population file was given")
    return float(sum(p for n, p in zip(names, pv) if n in BG))


def limit_memory():
    """Crowded fields made this program grow to 20 GB, and Linux killed it (2026-12-15, three times). With a limit it gets a MemoryError
    of its own and the machine is never short. VIC_FPP_GB, default 10."""
    try:
        import resource
        b = int(float(os.environ.get("VIC_FPP_GB", 10)) * 2 ** 30); resource.setrlimit(resource.RLIMIT_AS, (b, b))
    except (ImportError, ValueError, OSError) as e: print("no memory limit:", e, flush=True)

def main():
    limit_memory()
    folder = pathlib.Path(sys.argv[1]); tic = int(sys.argv[2])
    cc = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "none" else None
    filt = sys.argv[4] if len(sys.argv) > 4 else "TESS"
    runs = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    fit = json.load(open(folder / "fit.json"))
    P, depth, T14 = fit["period"], fit["depth_ppm"] / 1e6, fit["duration_h"] / 24
    consts = {int(k): v for k, v in json.load(open(vpath("state/sectors.json"))).items()}
    # Sectors with SPOC 2-min target pixel files: aperture pixels in CCD coordinates.
    two = [s for s in fit["sectors"] if s in consts]
    import os
    if os.environ.get("FPP_SECTORS"):        # explicit choice, e.g. when a TESScut cutout will not download
        two = [int(x) for x in os.environ["FPP_SECTORS"].split(",")]
    else:
        two = list(reversed(two[-12:]))
    sectors, aps, used = [], [], []
    for s in two:
        k = consts[s]
        uri = f"mast:TESS/product/tess{k['ts']}-s{s:04d}-{tic:016d}-{k['scid']}-s_tp.fits"
        r = requests.get("https://mast.stsci.edu/api/v0.1/Download/file?uri=" + uri, timeout=300)
        if r.status_code != 200 or r.content[:6] != b"SIMPLE": continue
        with fits.open(io.BytesIO(r.content)) as h:
            ap = h[2].data; c0, r0 = h[2].header["CRVAL1P"], h[2].header["CRVAL2P"]
        rows, cols = np.where((ap & 2) > 0)
        sectors.append(s); aps.append(np.array([[c0 + c, r0 + rr] for rr, c in zip(rows, cols)]))
        used.append(dict(sector=s, tpf=uri, sha256=hashlib.sha256(r.content).hexdigest(), aperture_pixels=len(rows)))
        if len(sectors) == 3: break
    # Stars with FFI data only (no SPOC 2-min target pixel file): take the photometric aperture from the
    # light-curve files the search itself used (TESS-SPOC HLSP and SPOC LC files carry an APERTURE extension
    # with the same bitmask and CRVAL1P/CRVAL2P pixel origin), most recent sectors first.
    if len(sectors) < 3 and not os.environ.get("FPP_SECTORS"):
        for u in reversed(fit.get("urls", [])):
            if len(sectors) == 3: break
            try:
                r = requests.get(u, timeout=300)
                if r.status_code != 200 or r.content[:6] != b"SIMPLE": continue
                with fits.open(io.BytesIO(r.content)) as h:
                    s = int(h[0].header["SECTOR"])
                    if s in sectors or "APERTURE" not in h: continue
                    ap = h["APERTURE"].data; c0, r0 = h["APERTURE"].header["CRVAL1P"], h["APERTURE"].header["CRVAL2P"]
                rows, cols = np.where((ap & 2) > 0)
                if len(rows) == 0: continue
                sectors.append(s); aps.append(np.array([[c0 + c, r0 + rr] for rr, c in zip(rows, cols)]))
                used.append(dict(sector=s, aperture_source="light-curve APERTURE extension", file=u,
                                 sha256=hashlib.sha256(r.content).hexdigest(), aperture_pixels=len(rows)))
            except Exception as e:
                print("aperture from light curve failed", u[-60:], repr(e)[:100], flush=True)
    print("sectors with apertures:", sectors, [len(a) for a in aps], flush=True)
    if not sectors or any(len(a) == 0 for a in aps):
        raise SystemExit("ABORT: no SPOC aperture pixels for the requested sectors; an FPP without apertures is meaningless")
    # Folded light curve from the package's in-transit data, binned to 5 minutes in phase. With few transits most 5-minute bins hold
    # fewer than 3 points: then wider bins, and no result at all from fewer than 20 of them (TIC 422771673 was judged on one bin).
    d = pd.read_csv(folder / "in_transit_data.csv")
    x = d.phase_hours.values / 24; y = 1 + d.rel_flux_ppm.values / 1e6
    for width in (5, 10, 15, 20):
        edges = np.arange(-3 * T14, 3 * T14 + 1e-9, width / 1440)
        idx = np.digitize(x, edges); full = [i for i in range(1, len(edges)) if (idx == i).sum() >= 3]
        if len(full) >= 0.5 * (len(edges) - 1): break
    if len(full) < 20: raise SystemExit(f"ABORT: only {len(full)} phase bins have data; too little for an FPP")
    bx = np.array([x[idx == i].mean() for i in full])
    by = np.array([y[idx == i].mean() for i in full])
    oot = np.abs(bx) > 0.6 * T14
    err = float(np.std(by[oot]))
    print(f"folded points {len(bx)} of {width} min, out-of-transit scatter {err*1e6:.0f} ppm", flush=True)
    import triceratops.triceratops as tr, contextlib, re
    # Decision 0057: TESScut cutouts are kept on disk (an archive cutout of a past sector never changes), so a retry of init()
    # downloads only the sectors that failed, and a later run (daily INCOMPLETE retry) none. TRICERATOPS reads only tess_cuts[0].hdu.
    class _Cut:
        def __init__(self, hdu): self.hdu = hdu
    class _Search:
        def __init__(self, real, coord, sector): self.real, self.coord, self.sector = real, coord, sector
        def download_all(self, cutout_size=None, **kw):
            d = pathlib.Path(vpath("state")) / "triceratops" / "cutouts"; d.mkdir(parents=True, exist_ok=True)
            n = cutout_size[0] if cutout_size else 0
            f = d / f"tesscut_{self.coord.ra.deg:.6f}_{self.coord.dec.deg:.6f}_s{int(self.sector)}_{n}.fits"
            if f.exists():
                try: return [_Cut(fits.open(f))]
                except OSError: f.unlink()
            # 2026-12-23: lightkurve's search_tesscut first queries the MAST Discovery Portal, which intermittently never answers
            # (stack dump: astroquery discovery_portal waiting for the HTTP status line; 6 calibration runs killed at 30 min).
            # The cutout itself comes from the TESScut API, so ask it directly (bounded timeouts, 3 tries); the portal route stays
            # as the fallback, with astroquery's MAST timeout lowered from 600 s to 120 s.
            for k in range(3):
                try:
                    import zipfile
                    r = requests.get("https://mast.stsci.edu/tesscut/api/v0.1/astrocut", timeout=(30, 300), params=dict(
                        ra=f"{self.coord.ra.deg:.6f}", dec=f"{self.coord.dec.deg:.6f}", y=n or 15, x=n or 15, sector=int(self.sector)))
                    if r.status_code == 200 and r.content[:2] == b"PK":
                        z = zipfile.ZipFile(io.BytesIO(r.content)); name = [x for x in z.namelist() if x.endswith(".fits")][0]
                        tmp = f.with_suffix(".tmp"); tmp.write_bytes(z.read(name)); os.replace(tmp, f)
                        return [_Cut(fits.open(f))]
                    print(f"TESScut direct: HTTP {r.status_code} for sector {self.sector}", flush=True)
                except Exception as e: print(f"TESScut direct try {k + 1}:", repr(e)[:120], flush=True)
                time.sleep(20 * (k + 1))
            from astroquery.mast import conf as _mconf
            _mconf.timeout = 120
            got = self.real.search_tesscut(target=self.coord, sector=self.sector).download_all(cutout_size=cutout_size, **kw)
            try:
                tmp = f.with_suffix(".tmp"); got[0].hdu.writeto(tmp, overwrite=True); os.replace(tmp, f)
            except Exception as e: print("cutout not cached:", repr(e)[:120], flush=True)
            return got
    class _LK:
        def __init__(self, real): self.real = real
        def search_tesscut(self, target=None, sector=None, **kw): return _Search(self.real, target, sector)
        def __getattr__(self, k): return getattr(self.real, k)
    if not isinstance(tr.lightkurve, _LK): tr.lightkurve = _LK(tr.lightkurve)
    def init(secs):
        """TRICERATOPS skips a sector whose TESScut cutout fails (it only prints 'Sector N raised exception'), which leaves fewer
        pixel maps than apertures and crashed calc_depths with IndexError (4 leads INCOMPLETE on 2026-12-21). Returns the target
        and the sectors it skipped."""
        for attempt in range(5):
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf): t = tr.target(ID=tic, sectors=np.array(secs))
                return t, sorted({int(x) for x in re.findall(r"Sector (\d+) raised exception", buf.getvalue())})
            except Exception as e:
                print("target init retry", repr(e)[:200], flush=True); time.sleep(30 * (attempt + 1))
        raise SystemExit("ABORT: TRICERATOPS target could not be built")
    target, skipped = init(sectors)
    for attempt in range(2):                      # TESScut is flaky: try the skipped sectors again before giving them up
        if not skipped and len(target.pix_coords) == len(sectors): break
        print(f"TESScut failed for sectors {skipped}: retrying", flush=True); time.sleep(60 * (attempt + 1))
        target, skipped = init(sectors)
    if skipped or len(target.pix_coords) != len(sectors):
        keep = [i for i, s in enumerate(sectors) if s not in skipped]
        if not skipped or not keep: raise SystemExit(f"ABORT: TESScut cutouts missing for sectors {skipped or '?'}; pixel maps and apertures do not match")
        print(f"dropping sectors {skipped} (no TESScut cutout) with their apertures", flush=True)
        for u in used:
            if u["sector"] in skipped: u["dropped"] = "no TESScut cutout"
        sectors = [sectors[i] for i in keep]; aps = [aps[i] for i in keep]
        target, again = init(sectors)
        if again or len(target.pix_coords) != len(sectors): raise SystemExit("ABORT: TESScut cutouts keep failing")
    target.calc_depths(tdepth=depth, all_ap_pixels=aps)
    # 2026-12-25 (L61): TRICERATOPS 1.1.0 builds the field-star population for the six background scenarios (DTP, DEB, DEBx2P,
    # BTP, BEB, BEBx2P) from a Gaia DR3 query in target(); if that query fails it returns None silently (verbose=0) and calc_probs
    # skips those scenarios, still returning an FPP. 4 of 59 B2 packages and 93 live scenario files were made that way. Now: retry
    # the query; if it still fails, no result (INCOMPLETE), never an FPP without the background scenarios.
    pop = getattr(target, "trilegal_fname", None)
    for attempt in range(4):
        if isinstance(pop, str) and os.path.exists(pop): break
        print(f"background population missing (Gaia query failed): retry {attempt + 1}", flush=True); time.sleep(60 * (attempt + 1))
        from triceratops.funcs import query_gaia_background
        st = target.stars
        try: pop = query_gaia_background(float(st["ra"].values[0]), float(st["dec"].values[0]), tic, verbose=1)
        except Exception as e: print("Gaia background query error", repr(e)[:200], flush=True); pop = None
        target.trilegal_fname = pop
    if not (isinstance(pop, str) and os.path.exists(pop)):
        raise SystemExit("ABORT: no background field-star population (Gaia DR3 query failed); an FPP without the background scenarios is not a result")
    popinfo = dict(source=getattr(target, "background_population_source", "gaia"), file=os.path.basename(pop),
                   sha256=hashlib.sha256(open(pop, "rb").read()).hexdigest(), stars=max(0, sum(1 for _ in open(pop)) - 1))
    print("background population", popinfo, flush=True)
    res = []; level = int(os.environ.get("FPP_LEVEL", 0))
    while len(res) < runs:
        i = len(res); t0 = time.time(); seed = (int(tic) * 1000 + i) % 2 ** 32
        np.random.seed(seed)                         # TRICERATOPS draws from numpy's global generator: each run reproducible (L61)
        try:
            target.calc_probs(time=bx, flux_0=by, flux_err_0=err, P_orb=P, contrast_curve_file=cc, filt=filt,
                              parallel=True, exptime=10 / 1440, verbose=0, N=SAMPLES[level])
        except MemoryError:
            level += 1; res = []                     # all runs of one result use the same number of samples
            if level == len(SAMPLES): raise SystemExit("ABORT: out of memory even with the fewest samples")
            print("out of memory: starting again in a fresh process with", SAMPLES[level], "samples", flush=True)
            # v4: memory of the failed run stays held (target object, traceback frames), so every smaller retry in the same process
            # started near the limit and 52 leads ended INCOMPLETE. A fresh process at the next level starts clean.
            os.environ["FPP_LEVEL"] = str(level); sys.stdout.flush()
            os.execv(sys.executable, [sys.executable, "-u"] + sys.argv)
        bgp = check_probs(target.probs, i + 1)
        res.append(dict(run=i + 1, seed=seed, FPP=float(target.FPP), NFPP=float(target.NFPP), seconds=round(time.time() - t0),
                        background_prob=bgp)); gc.collect()
        print(res[-1], flush=True)
        if i == 0:
            target.probs.to_csv(folder / f"triceratops_scenarios_run1{TAG}.csv", index=False)
            try:
                target.plot_fits(time=bx, flux_0=by, flux_err_0=err, save=True, fname=str(folder / f"triceratops_fits{TAG}"))
            except Exception as e:
                print("plot_fits failed", repr(e)[:120])
    fpp = np.array([r["FPP"] for r in res]); nfpp = np.array([r["NFPP"] for r in res])
    import triceratops.marginal_likelihoods as _ml
    patch = dict(applied=hasattr(_ml, "_ld_lookup"), name="Vic decision 0009: nearest-grid-point limb darkening",
                 ld_fallbacks=int(getattr(_ml, "LD_FALLBACKS", 0)),
                 marginal_likelihoods_sha256=hashlib.sha256(open(_ml.__file__, "rb").read()).hexdigest())
    out = dict(tool="TRICERATOPS 1.1.0 (Giacalone & Dressing 2020; Giacalone et al. 2021)", local_patch=patch,
               tic=tic, period=P, depth=depth,
               sectors_for_apertures=used, contrast_curve=cc, contrast_filter=filt if cc else None,
               contrast_curve_sha256=hashlib.sha256(open(cc, "rb").read()).hexdigest() if cc else None,
               folded_points=len(bx), bin_minutes=width, flux_err=err, exptime_days=10 / 1440, N_samples=SAMPLES[level], runs=res,
               background_population=popinfo,
               FPP_mean=float(fpp.mean()), FPP_std=float(fpp.std(ddof=1)) if runs > 1 else None,
               NFPP_mean=float(nfpp.mean()), NFPP_std=float(nfpp.std(ddof=1)) if runs > 1 else None,
               validation_thresholds="Giacalone et al. 2021: validated if FPP < 0.015 and NFPP < 0.001; likely planet if FPP < 0.5 and NFPP < 0.001")
    json.dump(out, open(folder / f"triceratops_fpp{TAG}.json", "w"), indent=1)
    print(f"FPP {out['FPP_mean']:.4f} +/- {out['FPP_std']}, NFPP {out['NFPP_mean']:.2e} +/- {out['NFPP_std']}", flush=True)

if __name__ == "__main__":
    main()
