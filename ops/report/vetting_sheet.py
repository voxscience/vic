"""TFOP-style vetting sheet for one candidate (reporting only; reads the live database, writes one PDF and one JSON).

  VIC_ROOT=/var/lib/vic python vetting_sheet.py TIC PERIOD OUTDIR

Adds what a TESS vetter or a TFOP SG1 observer looks for first, and what the old VETTING_SUMMARY.pdf lacked:
 1. phase-folded, binned primary transit, and odd vs even transits;
 2. binned light curve around phase 0.5 (primary masked) with the measured secondary depth and its 3-sigma upper limit;
 3. difference image (out minus in transit) and direct image of the clearest recent TESScut sector, with the target and the
    Gaia DR3 neighbours marked from the image WCS, and a 21-arcsec TESS pixel for scale;
 4. host star: Tmag, Teff, radius, log g, mass, Gaia DR3 RUWE, contamination ratio; transit shape (flat fraction, a/R*);
 5. NEB table: every Gaia DR3 source within 2.5 arcmin bright enough to cause the signal, with the eclipse depth it would
    need (depth x flux ratio). Sources that would need > 100% are left out (they cannot cause it).
Light curve: the pipeline's own (download_star -> prepare -> analyze), exactly as the search and check S5 use it."""
import os as _o, sys as _s; _s.path.insert(0, _o.environ.get("VIC_CODE", "/opt/vic/current"))   # VIC_CODE: a frozen worktree (trial runs)
import sys, io, json, zipfile, time, pathlib, warnings, numpy as np, requests
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
from astropy.wcs import WCS
from vic.db import connect
from vic.fetch import download_star, plan
from vic.known import load as load_known
from vic.analyze import analyze, prepare
from vic.vet import box_fit, mask
from vic import ffi_diff

TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
SV = __import__("vic.config", fromlist=["ROOT"]).ROOT / "state" / "science_value.json"   # follow-up block (K, TSM, ESM)


def _withdrawn():
    """Objects withdrawn as recommended candidates (ops/publish/overlay/candidates/withdrawn.json; CORRECTIONS.md is the record)."""
    import json as _j, pathlib as _pl
    f = _pl.Path(__file__).resolve().parents[1] / "publish" / "overlay" / "candidates" / "withdrawn.json"
    return {k: v for k, v in _j.loads(f.read_text()).items() if not k.startswith("_")} if f.exists() else {}

def gaia_cone(ra, dec, r_arcmin=2.5):
    q = (f"SELECT source_id, ra, dec, phot_g_mean_mag, ruwe, astrometric_excess_noise, astrometric_excess_noise_sig FROM gaiadr3.gaia_source WHERE "
         f"1=CONTAINS(POINT(ra,dec),CIRCLE({ra},{dec},{r_arcmin / 60})) AND phot_g_mean_mag IS NOT NULL")
    for i in range(4):
        try:
            r = requests.post(TAP, timeout=120, data=dict(REQUEST="doQuery", LANG="ADQL", FORMAT="json", QUERY=q))
            if r.status_code == 200:
                j = r.json(); cols = [c["name"] for c in j["metadata"]]
                return [dict(zip(cols, row)) for row in j["data"]]
        except (requests.RequestException, ValueError): pass
        time.sleep(15 * (i + 1))
    return None

def binned(x, y, w, edges):
    i = np.digitize(x, edges) - 1; out = []
    for k in range(len(edges) - 1):
        m = i == k
        if m.sum() >= 3:
            ww = w[m]; out.append(((edges[k] + edges[k + 1]) / 2, np.sum(y[m] * ww) / ww.sum(), 1 / np.sqrt(ww.sum())))
    return np.array(out) if out else np.zeros((0, 3))

def tesscut_wcs(ra, dec, sector):
    b = ffi_diff._http(ffi_diff.CUT.format(ra=ra, dec=dec, n=ffi_diff.N, s=sector))
    if not b or b[:2] != b"PK": return None
    z = zipfile.ZipFile(io.BytesIO(b)); n = [x for x in z.namelist() if x.endswith(".fits")]
    with fits.open(io.BytesIO(z.read(n[0])), memmap=False) as h, warnings.catch_warnings():
        warnings.simplefilter("ignore"); return WCS(h[2].header).celestial

def tri_runs(tic, root=None):
    """C4: summary of the independent TRICERATOPS runs in state/fpp20/TIC<tic>_<signal>.log (one dict line per run)."""
    import ast, glob
    from vic.config import STATE
    fs = sorted(glob.glob(str((root or STATE) / "fpp20" / f"TIC{tic}_*.log")))
    if not fs: return None
    runs = []
    for line in open(fs[-1]):
        line = line.strip()
        if line.startswith("{'run'"):
            try: runs.append(ast.literal_eval(line))
            except (ValueError, SyntaxError): pass
    if not runs: return None
    f = np.array([r["FPP"] for r in runs], float); nf = np.array([r["NFPP"] for r in runs], float)
    return dict(n=len(runs), file=pathlib.Path(fs[-1]).name, fpp_mean=float(f.mean()), fpp_sd=float(f.std(ddof=1)) if len(f) > 1 else float("nan"),
                fpp_min=float(f.min()), fpp_max=float(f.max()), nfpp_mean=float(nf.mean()), nfpp_max=float(nf.max()),
                meets_c4=bool(len(runs) >= 20 and f.mean() < 0.015 and nf.mean() < 1e-3))

def main():
    tic, period, outdir = int(sys.argv[1]), float(sys.argv[2]), pathlib.Path(sys.argv[3]); outdir.mkdir(parents=True, exist_ok=True)
    c = connect()
    r = c.execute("SELECT tic,priority,nsec,tmag,teff,rad,known_toi,ra,dec,sectors FROM targets WHERE tic=?", (tic,)).fetchone()
    row = dict(zip(("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors"), r))
    sp = c.execute("SELECT ruwe, contratio, logg, gmag FROM star_props WHERE tic=?", (tic,)).fetchone() or (None,) * 4
    with ThreadPoolExecutor(12) as pool: lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
    _, sigs, _ = analyze(tic, prepare(lc, row), lc["meta"], row, load_known().get(tic, []), keep_work=True)
    hit = [s for s in sigs if s.get("kind") == "periodic" and s.get("period") and abs(s["period"] / period - 1) < 0.003]
    if not hit: raise SystemExit(f"signal at P={period} not found")
    s = hit[0]; L = s["_work"].get("native") or s["_work"]
    P, t0, D = s["period"], s["t0"] - 2457000.0, s["dur_h"] / 24
    t, y, w = L["t"], L["r"], 1 / L["sig"] ** 2
    ph = ((t - t0) / P + 0.5) % 1 - 0.5                   # primary at 0
    prim = box_fit(t, y, w, P, t0, D)
    m = mask(dict(L), P, t0, D, f=1.5); tm, ym, wm = m["t"], m["r"], 1 / m["sig"] ** 2
    sec = box_fit(tm, ym, wm, P, t0 + 0.5 * P, D)         # secondary exactly at phase 0.5 (circular orbit)
    sec_lim = max(sec["depth"], 0) + 3 * sec["err"]
    best = (0.5, 0.0)
    for q in np.linspace(0.25, 0.75, 41):                 # the S2/S5 grid: where is the deepest dip?
        b_ = box_fit(tm, ym, wm, P, t0 + q * P, D)
        if b_["err"] > 0 and b_["depth"] / b_["err"] > best[1]: best = (float(q), float(b_["depth"] / b_["err"]))
    s5 = None
    for fj in pathlib.Path("/var/lib/vic/state/secondary").glob(f"TIC{tic}_P*.json"):
        j_ = json.load(open(fj))
        if abs(j_["period"] / P - 1) < 1e-3: s5 = round(j_["fap"], 3)
    epoch = np.round((t - t0) / P).astype(int)

    # Gaia neighbours and the depth each would need
    gt = gaia_cone(row["ra"], row["dec"]); neb = []; tgt = None
    if gt:
        for g in gt: g["sep"] = 3600 * np.hypot((g["ra"] - row["ra"]) * np.cos(np.radians(row["dec"])), g["dec"] - row["dec"])
        tgt = min((g for g in gt if g["sep"] < 10), key=lambda g: abs(g["phot_g_mean_mag"] - ((row["tmag"] or 12) + 0.4)), default=None)
        if tgt:
            Ft = 10 ** (-0.4 * tgt["phot_g_mean_mag"])
            for g in gt:
                if g is tgt: continue
                need = prim["depth"] * (Ft + 10 ** (-0.4 * g["phot_g_mean_mag"])) / 10 ** (-0.4 * g["phot_g_mean_mag"])
                if need <= 1.0: neb.append(dict(source_id=g["source_id"], sep_arcsec=round(g["sep"], 1), pa_deg=round(float(np.degrees(np.arctan2((g["ra"] - row["ra"]) * np.cos(np.radians(row["dec"])), g["dec"] - row["dec"])) % 360), 0), G=round(g["phot_g_mean_mag"], 2),
                                                dG=round(g["phot_g_mean_mag"] - tgt["phot_g_mean_mag"], 2), depth_needed=round(need, 4)))
            neb.sort(key=lambda x: x["sep_arcsec"])

    # stored verification of this signal (for the 0077 combined source position), if a package exists
    ver = {}
    try:
        from vic.config import localize
        pk = c.execute("SELECT r.package FROM reviews r JOIN signals s ON s.id = r.signal_id WHERE s.tic=? AND abs(s.period/?-1)<0.003 "
                       "AND r.package IS NOT NULL ORDER BY r.rowid DESC LIMIT 1", (tic, P)).fetchone()
        if pk: ver = json.load(open(pathlib.Path(localize(pk[0])) / "verification.json"))
    except Exception:
        ver = {}
    if "diff_image_0077" not in ver or "aperture_0082" not in ver:
        # C2: the stored package predates decisions 0077/0082; measure the pixel tests now with the running code, on the same
        # signal (verify.run as the deep stage calls it; reporting only), and keep the result beside the sheet
        try:
            from vic import verify
            from vic.analyze import stellar
            rho_ = stellar({}, dict(rad=row["rad"], teff=row["teff"]))[1]
            (outdir / f"TIC{tic}_pixel_tests").mkdir(exist_ok=True)
            ver = verify.run(tic, row["ra"], row["dec"], row["sectors"], P, t0, D, max(prim["depth"], 1e-6), rho_, outdir / f"TIC{tic}_pixel_tests")
            ver["_measured_for_sheet"] = True
        except Exception as e:
            print("pixel tests not measured:", repr(e)[:200])
    ffi = None
    if not any(f.get("kind") == "tpf" for f in ver.get("input_files", [])) or (ver.get("diff_image_0077") or {}).get("verdict") == "inconclusive":
        # C2 for stars without 2-minute target pixel files: PRF-fitted TESScut difference images (decision 0016, validated in
        # docs/ops/ffi_validation.md), with the sky-frame combined position and its error from the sector scatter
        try:
            from vic import ffi_diff as _fd      # alias: a bare name here would shadow the module-level ffi_diff in main()
            ffi = _fd.run(tic, row["ra"], row["dec"], P, t0, D, n_sectors=20)
            b_ = ffi.get("best") or {}
            ffi = dict(rule="0016", verdict=ffi["verdict"], best_sector=b_.get("sector"), best_offset_arcsec=b_.get("offset_arcsec"), best_quality=b_.get("quality"),
                       aperture_sig=b_.get("aperture_sig"), halo_ratio=b_.get("halo_ratio"), combined=ffi.get("combined"), ghost=ffi.get("ghost"), far=ffi.get("far"),
                       sectors=[{k: x.get(k) for k in ("sector", "offset_arcsec", "quality", "fit_snr", "aperture_sig")} for x in ffi["sectors"]], tried=ffi["tried"])
        except Exception as e:
            print("FFI difference images not measured:", repr(e)[:200]); ffi = None

    # difference image of the most recent usable sector (decision 0016/0042 method)
    img = None
    fd = c.execute("SELECT detail FROM ffi_diff WHERE signal_id IN (SELECT id FROM signals WHERE tic=? AND abs(period/?-1)<0.003) "
                   "ORDER BY rowid DESC LIMIT 1", (tic, P)).fetchone()
    secs = [x["sector"] for x in json.loads(fd[0]).get("sectors", [])] if fd and fd[0] else []
    for sct in sorted(secs, reverse=True)[:3]:
        cut = ffi_diff.cutout(row["ra"], row["dec"], sct)
        im = cut and ffi_diff.diff(cut, P, t0, D)
        if im is None: continue
        wcs = tesscut_wcs(row["ra"], row["dec"], sct)
        img = dict(sector=sct, dif=im["dif"], err=im["err"], oot=im["oot"], n=im["n"], x=cut["x"], y=cut["y"], wcs=wcs); break

    # the package of THIS signal: period within 0.1%, newest first (a star can have packages for other periods or older fits)
    fits_ = []
    from vic.config import ROOT as _ROOT
    for fp in (_ROOT / "outbox").glob(f"TIC{tic}_s*/evidence/fit.json"):
        try: j_ = json.load(open(fp))
        except Exception: continue
        if abs(j_.get("period", 0) / P - 1) < 1e-3: fits_.append((fp.stat().st_mtime, str(fp), j_))
    fits_.sort(reverse=True); f = fits_[0][2] if fits_ else {}
    fit_source = fits_[0][1].split("/outbox/")[1].split("/")[0] if fits_ else None
    # B3/B4: the depth printed as THE depth is the review fit's (the quantity the checks used and every other record carries);
    # this sheet's own box depth on its fold is shown beside it, labelled
    dep_ppm, dep_err = (f["depth_ppm"], f["depth_err_ppm"]) if f.get("depth_ppm") and f.get("depth_err_ppm") else (prim["depth"] * 1e6, prim["err"] * 1e6)
    rs = f.get("rstar") or row["rad"]; k = np.sqrt(max(prim["depth"], 0))
    aR = (1 + k) / np.sin(np.pi * D / P) if D < P else None            # b = 0 approximation, from the total duration
    info = dict(deepest_dip_phase=best[0], deepest_dip_sigma=best[1], s5_fap=s5, tic=tic, period=P, t0_btjd=t0, dur_h=D * 24, depth_ppm=dep_ppm, depth_err_ppm=dep_err,
                depth_source="review fit (package)" if f.get("depth_ppm") else "box fit on this sheet's fold", box_depth_ppm=prim["depth"] * 1e6, box_depth_err_ppm=prim["err"] * 1e6,
                secondary_ppm=sec["depth"] * 1e6, secondary_err_ppm=sec["err"] * 1e6, secondary_3sigma_limit_ppm=sec_lim * 1e6,
                tmag=row["tmag"], teff=row["teff"] or f.get("teff"), rstar=rs, rstar_source=f.get("rstar_source"),
                logg=sp[2], ruwe=sp[0], contamination=sp[1], rp_re=f.get("rp_re"), rp_rs=f.get("rp_rs"),
                flat_fraction=f.get("flat_fraction"), aR_b0=aR, rho_max_ratio=f.get("rho_max_ratio"),
                fit_package=fit_source, neb=neb, n_gaia_2p5arcmin=len(gt) if gt else None, diff_sector=img and img["sector"],
                diff_image_0077=ver.get("diff_image_0077"), aperture_0082=ver.get("aperture_0082"), pixel_tests_measured_for_sheet=bool(ver.get("_measured_for_sheet")), ffi_diff_0016=ffi)

    info["status"] = ("withdrawn: " + _withdrawn()[str(tic)]) if str(tic) in _withdrawn() else "planet candidate, not validated"
    with PdfPages(outdir / f"TIC{tic}_VETTING_SHEET.pdf") as pdf:
        fig = plt.figure(figsize=(8.27, 11.69))
        wd = _withdrawn().get(str(tic))
        fig.text(0.05, 0.965, f"TIC {tic}: vetting sheet " + ("(WITHDRAWN, see CORRECTIONS.md)" if wd else "(planet candidate, not validated)"),
                 size=14, weight="bold", color="firebrick" if wd else "black")
        if wd: fig.text(0.05, 0.952, wd, size=8, color="firebrick")
        fig.text(0.05, 0.945, f"P = {P:.6f} d   T0 = {t0 + 2457000:.5f} BJD_TDB   T14 = {D * 24:.2f} h   depth = {dep_ppm:.0f} +/- {dep_err:.0f} ppm (review fit; "
                              f"box on this fold {prim['depth'] * 1e6:.0f} +/- {prim['err'] * 1e6:.0f})   {len(np.unique(epoch[np.abs(ph * P) < D / 2]))} transits", size=8.5)
        r_ = lambda v, n: "n/a" if v is None else round(float(v), n)
        lines = [f"Host: Tmag {r_(row['tmag'], 2)}, Teff {r_(info['teff'], 0)} K, R* {r_(rs, 2)} Rsun ({info['rstar_source'] or 'TIC'}), log g {r_(sp[2], 2)}, "
                 f"Gaia DR3 RUWE {r_(sp[0], 2)}, TIC contamination ratio {r_(sp[1], 3)}",
                 f"Shape: Rp/R* {r_(info['rp_rs'], 4)}, Rp {r_(info['rp_re'], 2)} Re, flat-bottom fraction {r_(info['flat_fraction'], 2)} (V-shaped -> 0), "
                 f"a/R* (b=0) {r_(aR, 1)}; max transit-implied density (b=0) / catalogue density {r_(info['rho_max_ratio'], 2)} "
                 f"(near or above 1: duration consistent with the star; Vic flags below 1/6)",
                 f"Deepest dip anywhere in phase 0.25-0.75 (the S2/S5 search): {best[1]:.2f} sigma at phase {best[0]:.3f}; "
                 f"S5 FAP vs this star's noise {s5 if s5 is not None else 'not measured'} (GOLD >= 0.05)",
                 f"Secondary at phase 0.5: {sec['depth'] * 1e6:.0f} +/- {sec['err'] * 1e6:.0f} ppm (3-sigma upper limit {sec_lim * 1e6:.0f} ppm; "
                 f"{100 * sec_lim / max(prim['depth'], 1e-9):.0f}% of the primary)",
                 f"Gaia DR3 astrometry of the target: RUWE {r_(tgt and tgt.get('ruwe'), 2)}, astrometric excess noise {r_(tgt and tgt.get('astrometric_excess_noise'), 3)} mas "
                 f"(significance {r_(tgt and tgt.get('astrometric_excess_noise_sig'), 1)}; above 2 suggests an unresolved companion)"]
        sv = next((x for x in (json.load(open(SV)) if SV.exists() else []) if x["tic"] == tic and abs(x["period_d"] / P - 1) < 0.01), None)
        lines.append("Follow-up value IF the signal is a planet: " + (f"predicted RV semi-amplitude K {r_(sv['K_pred_ms'], 1)} m/s (Chen & Kipping 2017 mass), "
                     f"TSM {r_(sv['tsm'], 0)}, ESM {r_(sv['esm'], 1)} (Kempton et al. 2018), Teq {r_(sv['teq_k'], 0)} K; {', '.join(sv['regimes']) or 'no under-sampled regime'}"
                     if sv else "not computed (science_value.json has no entry)"))
        info["followup"] = sv
        info["triceratops"] = tri = tri_runs(tic)
        lines.append("TRICERATOPS (Giacalone et al. 2021): " + (
            f"{tri['n']} independent runs; FPP mean {tri['fpp_mean']:.4f}, s.d. {tri['fpp_sd']:.4f}, range {tri['fpp_min']:.4f}-{tri['fpp_max']:.4f}; "
            f"NFPP mean {tri['nfpp_mean']:.1e}, max {tri['nfpp_max']:.1e}. Trust test C4 threshold (FPP < 0.015 and NFPP < 1e-3, >= 20 runs): "
            f"{'met' if tri['meets_c4'] else 'not met'}. A low FPP is not a validation: TRICERATOPS itself is being calibrated (0062 TRI)."
            if tri else "no 20-run result (state/fpp20); single-run values in the scorecard only"))
        import textwrap
        lines = [w for l in lines for w in textwrap.wrap(l, 165, subsequent_indent='    ')]
        for i, l in enumerate(lines): fig.text(0.05, 0.928 - 0.0108 * i, l, size=6.3)
        e = np.linspace(-3 * D, 3 * D, 61)
        a1 = fig.add_axes([0.07, 0.635, 0.40, 0.16]); bp = binned(ph * P, y, w, e)
        a1.plot(ph[np.abs(ph * P) < 3 * D] * P * 24, y[np.abs(ph * P) < 3 * D] * 1e6, ",", color="0.75")
        a1.errorbar(bp[:, 0] * 24, bp[:, 1] * 1e6, bp[:, 2] * 1e6, fmt="o", ms=3, color="k"); a1.axhline(-prim["depth"] * 1e6, color="C3", lw=0.8)
        lo = min(bp[:, 1].min(), -prim["depth"]) * 1e6; a1.set_ylim(1.8 * lo, -0.9 * lo)
        a1.set_title("primary, binned", size=8); a1.set_xlabel("hours from mid-transit", size=7); a1.set_ylabel("ppm", size=7)
        a2 = fig.add_axes([0.56, 0.635, 0.40, 0.16]); ph2 = ((tm - t0) / P) % 1 - 0.5
        e2 = np.arange(-0.25 * P, 0.25 * P + D / 3, D / 3); bs = binned(ph2 * P, ym, wm, e2)     # the whole S2/S5 search range
        a2.plot(ph2[np.abs(ph2) < 0.25] * P * 24, ym[np.abs(ph2) < 0.25] * 1e6, ",", color="0.75")
        a2.errorbar(bs[:, 0] * 24, bs[:, 1] * 1e6, bs[:, 2] * 1e6, fmt="o", ms=3, color="k")
        a2.axhline(-sec_lim * 1e6, color="C1", lw=0.8, ls="--", label="3-sigma limit"); a2.axhline(0, color="0.5", lw=0.5)
        a2.axvline((best[0] - 0.5) * P * 24, color="C3", lw=0.6, ls=":", label=f"deepest dip, {best[1]:.1f} sigma")
        a2.set_ylim(a1.get_ylim()); a2.set_title("phases 0.25-0.75 (primary masked), same scale", size=8); a2.legend(fontsize=6)
        a2.set_xlabel("hours from phase 0.5", size=7)
        a3 = fig.add_axes([0.07, 0.40, 0.40, 0.175])
        for par, col in ((0, "C0"), (1, "C3")):
            mm = (epoch % 2 == par); b = binned(ph[mm] * P, y[mm], w[mm], e)
            a3.errorbar(b[:, 0] * 24, b[:, 1] * 1e6, b[:, 2] * 1e6, fmt="o", ms=3, color=col, label="even" if par == 0 else "odd")
        a3.legend(fontsize=6); a3.set_title("odd vs even transits", size=8); a3.set_xlabel("hours from mid-transit", size=7)
        if img:
            for j, (key, ttl) in enumerate((("oot", "direct image"), ("dif", "difference (out - in)"))):
                ax = fig.add_axes([0.53 + 0.235 * j, 0.40, 0.21, 0.175]); ax.imshow(img[key], origin="lower", cmap="viridis")
                ax.plot(img["x"], img["y"], "r+", ms=12, mew=1.5)
                if img["wcs"] is not None and neb:
                    for n_, g in enumerate(neb[:15], 1):
                        src = next(x for x in gt if x["source_id"] == g["source_id"])
                        gx, gy = img["wcs"].world_to_pixel_values(src["ra"], src["dec"])
                        if -0.5 < gx < img[key].shape[1] - 0.5 and -0.5 < gy < img[key].shape[0] - 0.5:
                            ax.plot(gx, gy, "wo", mfc="none", ms=6, mew=0.8); ax.text(gx + 0.3, gy + 0.3, str(n_), color="w", size=6)
                d77 = (ver.get("diff_image_0077") or {}).get("ref", {}).get("wcs") if isinstance(ver, dict) else None
                sky77 = str((ver.get("diff_image_0077") or {}).get("frame", "")).startswith("sky")
                if not (d77 and "ex_px" in d77) and ffi and ffi.get("combined"):
                    cb = ffi["combined"]; sky77 = True       # FFI combined position: arcsec east/north -> the 21" units used below
                    d77 = dict(dx_px=cb["east_arcsec"] / 21.0, dy_px=cb["north_arcsec"] / 21.0, ex_px=cb["err_east"] / 21.0, ey_px=cb["err_north"] / 21.0)
                if key == "dif" and d77 and "ex_px" in d77:
                    # combined source position of all sectors (decision 0077 v3) with its 1- and 3-sigma error ellipses
                    from matplotlib.patches import Ellipse
                    ddx, ddy, ea, eb = d77["dx_px"], d77["dy_px"], d77["ex_px"], d77["ey_px"]
                    if sky77 and img["wcs"] is not None:
                        # offsets are east/north in 21" units: map onto this cutout's pixel axes; the ellipse becomes a circle of the
                        # larger axis (its orientation is not carried across the frame change)
                        M = 3600.0 * np.asarray(img["wcs"].pixel_scale_matrix) / 21.0; ddx, ddy = np.linalg.solve(M, [ddx, ddy]); ea = eb = max(ea, eb)
                    sx, sy = img["x"] + ddx, img["y"] + ddy
                    for k_, ls_ in ((1, "-"), (3, "--")):
                        ax.add_patch(Ellipse((sx, sy), 2 * k_ * ea, 2 * k_ * eb, fill=False, ec="orange", lw=0.9, ls=ls_))
                    ax.plot(sx, sy, "x", color="orange", ms=6)
                ax.set_title(f"S{img['sector']} {ttl}" + (f", {img['n']} transits" if key == "dif" else ""), size=7)
                ax.set_xticks([]); ax.set_yticks([])
            for k_, l_ in enumerate(("red +: target; circles: Gaia DR3 sources that could cause it (table); orange x and circles: source position,",
                                    "all sectors, 1 and 3 sigma (0077 on 2-min pixels, or 0016 on TESScut); 1 px = 21\"")): fig.text(0.53, 0.393 - 0.0085 * k_, l_, size=5.2)
        apv = ver.get("aperture_0082") if isinstance(ver, dict) else None; d7 = ver.get("diff_image_0077") if isinstance(ver, dict) else None
        if ffi:
            cb = ffi.get("combined")
            import textwrap as _tw
            _t = (("no 2-min pixel files" if not any(f_.get("kind") == "tpf" for f_ in ver.get("input_files", [])) else "2-min difference image inconclusive") + f": TESScut PRF difference images (0016; on-target injections 80/84 recovered): {ffi['verdict']}, best S{ffi['best_sector']} "
                     f"{(ffi['best_offset_arcsec'] or 0):.1f}\" (fit quality {(ffi['best_quality'] or 0):.2f}); "
                     + (f"all-sector position {cb['offset_arcsec']:.1f}\" +- {max(cb['err_east'], cb['err_north']):.1f}\" ({cb['n_sectors']} sectors, fit quality >= {cb.get('quality_min', 0.7)}); " if cb else "all-sector position: < 2 sectors pass the fit limits; ")
                     + f"aperture test (ring minus core depth): {(ffi['aperture_sig'] or 0):+.1f} sigma")
            for k_, l_ in enumerate(_tw.wrap(_t, 100)[:3]): fig.text(0.53, 0.376 - 0.0085 * k_, l_, size=5.2)
        elif apv or d7:
            fig.text(0.53, 0.372, (f"difference image (0077): {d7['verdict']}, {d7.get('why', '')}; " if d7 else "")
                     + (f"aperture test (0082): {apv['verdict']}, {apv.get('why', '')}" if apv else ""), size=5.5)
        y0 = 0.35; fig.text(0.05, y0, "Nearby sources that could cause the signal (Gaia DR3, within 2.5 arcmin)", size=8.5, weight="bold"); y0 -= 0.017
        fig.text(0.05, y0, "#   Gaia DR3 source_id        sep (\")  PA(deg)  G      dG     eclipse depth needed", size=7, family="monospace"); y0 -= 0.014
        for n_, g in enumerate(neb[:15], 1):
            fig.text(0.05, y0, f"{n_:<3d} {g['source_id']:<24d} {g['sep_arcsec']:>7.1f}  {g['pa_deg']:>6.0f}   {g['G']:>5.2f}  {g['dG']:>5.2f}   {100 * g['depth_needed']:.1f}%",
                     size=7, family="monospace"); y0 -= 0.0135
        if len(neb) > 15: fig.text(0.05, y0, f"... and {len(neb) - 15} more (in the JSON)", size=7); y0 -= 0.0135
        if not neb: fig.text(0.05, y0, "none: no Gaia DR3 source within 2.5 arcmin is bright enough" if gt else "Gaia did not answer", size=7)
        fig.text(0.05, 0.02, "Built by Vic from public TESS data (SPOC / TESScut, MAST) and Gaia DR3 (ESA). Reporting only; not a validation.", size=6)
        pdf.savefig(fig); plt.close(fig)
        info["c3"] = transit_level_page(pdf, tic, lc, row, L, P, t0, D, prim)
    json.dump(info, open(outdir / f"TIC{tic}_vetting_sheet.json", "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in info.items() if k != "neb"}, default=float)); print(len(neb), "NEB candidates")

C3_FLOOR = 0.15     # decision 0084: detrender systematic, 15% of the depth, added to the agreement error (fixed on dev CP/KP)


def transit_level_page(pdf, tic, lc, row, L, P, t0, D, prim):
    """Trust test C3, page 2: every individual transit, a second independent detrending (wotan biweight, window max(3 T14, 0.5 d),
    Hippke et al. 2019) with the decision-0084 agreement rule, and the O-C diagram (shown; the O-C test is not calibrated, 0084)."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools"))
    import c3_check as C
    from wotan import flatten
    t, y, w = L["t"], L["r"], 1 / L["sig"] ** 2
    tr = C.transit_times(t, y, w, P, t0, D); oc = C.oc_test(tr)
    tb, fb, eb = C.bin10(lc); win = max(3 * D, 0.5)
    trend = flatten(tb, fb, method="biweight", window_length=win, edge_cutoff=0.0, break_tolerance=0.5, return_trend=True)[1]
    ok = np.isfinite(trend) & np.isfinite(fb) & (trend > 0)
    d2, e2 = C.box(tb[ok], fb[ok] / trend[ok] - 1, (trend[ok] / eb[ok]) ** 2, P, t0, D)
    d1, e1 = prim["depth"], prim["err"]
    agree = abs(d2 - d1) / np.sqrt(e1 ** 2 + e2 ** 2 + (C3_FLOOR * max(d1, 0)) ** 2)
    det = dict(vic_depth_ppm=d1 * 1e6, vic_err_ppm=e1 * 1e6, wotan_depth_ppm=d2 * 1e6, wotan_err_ppm=e2 * 1e6, wotan_window_d=win,
               agreement_sigma=float(agree), passes=bool(agree < 3 and d2 / e2 >= 7))
    ep = np.round((t - t0) / P).astype(int); near = np.abs(t - t0 - ep * P) < 2.5 * D
    epochs = sorted(set(ep[near & (np.abs(t - t0 - ep * P) < D / 2)]))
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.05, 0.965, f"TIC {tic}: transit-level checks (trust test C3)", size=14, weight="bold")
    fig.text(0.05, 0.945, f"Second detrending (wotan biweight, window {win:.2f} d): depth {d2 * 1e6:.0f} +/- {e2 * 1e6:.0f} ppm vs Vic "
             f"{d1 * 1e6:.0f} +/- {e1 * 1e6:.0f} ppm; difference {agree:.1f} sigma including a 15% detrender floor (decision 0084) -> "
             f"{'agrees' if det['passes'] else 'DOES NOT AGREE'} (rule: < 3 sigma and SNR >= 7).", size=6.5, wrap=True)
    nc = 6; nr = max(1, int(np.ceil(len(epochs) / nc))); nr_show = min(nr, 7); h = 0.62 / nr_show
    lim = None
    for i, e in enumerate(epochs[:nc * nr_show]):
        ax = fig.add_axes([0.06 + (i % nc) * 0.155, 0.90 - (i // nc + 1) * h, 0.14, h * 0.70])
        m = (ep == e) & near; hx = (t[m] - t0 - e * P) * 24
        ax.plot(hx, y[m] * 1e6, ".", ms=1.5, color="0.5")
        bx = binned(hx, y[m], w[m], np.linspace(-2.5 * D * 24, 2.5 * D * 24, 21)) if m.sum() > 10 else None
        if bx is not None and len(bx): ax.plot(bx[:, 0], bx[:, 1] * 1e6, "o", ms=2, color="k")
        ax.axvspan(-D * 12, D * 12, color="C1", alpha=0.12); ax.axhline(-d1 * 1e6, color="C3", lw=0.6)
        lim = lim or (-4 * d1 * 1e6, 3 * d1 * 1e6); ax.set_ylim(lim)     # scaled to the transit; raw points beyond are clipped
        x = next((z for z in tr if z.get("epoch") == e), None)
        ax.set_title(f"E{e}" + (f": {x['depth_ppm']:.0f} ppm" if x and x.get("depth_ppm") is not None else ""), size=5.5)
        ax.tick_params(labelsize=4.5)
    if len(epochs) > nc * nr_show:
        fig.text(0.06, 0.90 - nr_show * h - 0.012, f"{len(epochs) - nc * nr_show} more transits are listed with depths and times in the JSON.", size=6)
    ax = fig.add_axes([0.08, 0.06, 0.86, 0.17])
    oc_pts = [(z["epoch"], z["oc_min"], z["oc_err_min"]) for z in tr if z.get("oc_min") is not None and z.get("oc_err_min")]
    if oc_pts:
        a = np.array(oc_pts, float); ax.errorbar(a[:, 0], a[:, 1], a[:, 2], fmt="o", ms=3, color="k"); ax.axhline(0, color="0.6", lw=0.6)
    ax.set_xlabel("epoch", size=7); ax.set_ylabel("O-C (minutes)", size=7); ax.tick_params(labelsize=6)
    ax.set_title("O-C against the linear ephemeris, for inspection only.\nThe O-C test is NOT calibrated (decision 0084: it calls a timing "
                 "variation on too many confirmed planets) and is not used for any grade.", size=6.5)
    fig.text(0.05, 0.02, "Built by Vic from public TESS data (SPOC, MAST). Reporting only; not a validation.", size=6)
    pdf.savefig(fig); plt.close(fig)
    return dict(detrend=det, n_transits_shown=min(len(epochs), nc * nr_show), n_transits=len(epochs), transits=tr,
                oc={k: v for k, v in oc.items() if k != "points"})


if __name__ == "__main__":
    main()
