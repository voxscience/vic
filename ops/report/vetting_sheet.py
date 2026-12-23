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
import sys as _s; _s.path.insert(0, "/opt/vic/current")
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

def gaia_cone(ra, dec, r_arcmin=2.5):
    q = (f"SELECT source_id, ra, dec, phot_g_mean_mag, ruwe FROM gaiadr3.gaia_source WHERE "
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
                if need <= 1.0: neb.append(dict(source_id=g["source_id"], sep_arcsec=round(g["sep"], 1), G=round(g["phot_g_mean_mag"], 2),
                                                dG=round(g["phot_g_mean_mag"] - tgt["phot_g_mean_mag"], 2), depth_needed=round(need, 4)))
            neb.sort(key=lambda x: x["sep_arcsec"])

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
    for fp in pathlib.Path("/var/lib/vic/outbox").glob(f"TIC{tic}_s*/evidence/fit.json"):
        try: j_ = json.load(open(fp))
        except Exception: continue
        if abs(j_.get("period", 0) / P - 1) < 1e-3: fits_.append((fp.stat().st_mtime, str(fp), j_))
    fits_.sort(reverse=True); f = fits_[0][2] if fits_ else {}
    fit_source = fits_[0][1].split("/outbox/")[1].split("/")[0] if fits_ else None
    rs = f.get("rstar") or row["rad"]; k = np.sqrt(max(prim["depth"], 0))
    aR = (1 + k) / np.sin(np.pi * D / P) if D < P else None            # b = 0 approximation, from the total duration
    info = dict(deepest_dip_phase=best[0], deepest_dip_sigma=best[1], s5_fap=s5, tic=tic, period=P, t0_btjd=t0, dur_h=D * 24, depth_ppm=prim["depth"] * 1e6, depth_err_ppm=prim["err"] * 1e6,
                secondary_ppm=sec["depth"] * 1e6, secondary_err_ppm=sec["err"] * 1e6, secondary_3sigma_limit_ppm=sec_lim * 1e6,
                tmag=row["tmag"], teff=row["teff"] or f.get("teff"), rstar=rs, rstar_source=f.get("rstar_source"),
                logg=sp[2], ruwe=sp[0], contamination=sp[1], rp_re=f.get("rp_re"), rp_rs=f.get("rp_rs"),
                flat_fraction=f.get("flat_fraction"), aR_b0=aR, rho_max_ratio=f.get("rho_max_ratio"),
                fit_package=fit_source, neb=neb, n_gaia_2p5arcmin=len(gt) if gt else None, diff_sector=img and img["sector"])

    with PdfPages(outdir / f"TIC{tic}_VETTING_SHEET.pdf") as pdf:
        fig = plt.figure(figsize=(8.27, 11.69))
        fig.text(0.05, 0.965, f"TIC {tic}: vetting sheet (planet candidate, not validated)", size=14, weight="bold")
        fig.text(0.05, 0.945, f"P = {P:.6f} d   T0 = {t0 + 2457000:.5f} BJD_TDB   T14 = {D * 24:.2f} h   depth = {prim['depth'] * 1e6:.0f} +/- "
                              f"{prim['err'] * 1e6:.0f} ppm   {len(np.unique(epoch[np.abs(ph * P) < D / 2]))} transits", size=8.5)
        r_ = lambda v, n: "n/a" if v is None else round(float(v), n)
        lines = [f"Host: Tmag {r_(row['tmag'], 2)}, Teff {r_(info['teff'], 0)} K, R* {r_(rs, 2)} Rsun ({info['rstar_source'] or 'TIC'}), log g {r_(sp[2], 2)}, "
                 f"Gaia DR3 RUWE {r_(sp[0], 2)}, TIC contamination ratio {r_(sp[1], 3)}",
                 f"Shape: Rp/R* {r_(info['rp_rs'], 4)}, Rp {r_(info['rp_re'], 2)} Re, flat-bottom fraction {r_(info['flat_fraction'], 2)} (V-shaped -> 0), "
                 f"a/R* (b=0) {r_(aR, 1)}; max transit-implied density (b=0) / catalogue density {r_(info['rho_max_ratio'], 2)} "
                 f"(near or above 1: duration consistent with the star; Vic flags below 1/6)",
                 f"Deepest dip anywhere in phase 0.25-0.75 (the S2/S5 search): {best[1]:.2f} sigma at phase {best[0]:.3f}; "
                 f"S5 FAP vs this star's noise {s5 if s5 is not None else 'not measured'} (GOLD >= 0.05)",
                 f"Secondary at phase 0.5: {sec['depth'] * 1e6:.0f} +/- {sec['err'] * 1e6:.0f} ppm (3-sigma upper limit {sec_lim * 1e6:.0f} ppm; "
                 f"{100 * sec_lim / max(prim['depth'], 1e-9):.0f}% of the primary)"]
        for i, l in enumerate(lines): fig.text(0.05, 0.925 - 0.015 * i, l, size=7)
        e = np.linspace(-3 * D, 3 * D, 61)
        a1 = fig.add_axes([0.07, 0.66, 0.40, 0.2]); bp = binned(ph * P, y, w, e)
        a1.plot(ph[np.abs(ph * P) < 3 * D] * P * 24, y[np.abs(ph * P) < 3 * D] * 1e6, ",", color="0.75")
        a1.errorbar(bp[:, 0] * 24, bp[:, 1] * 1e6, bp[:, 2] * 1e6, fmt="o", ms=3, color="k"); a1.axhline(-prim["depth"] * 1e6, color="C3", lw=0.8)
        lo = min(bp[:, 1].min(), -prim["depth"]) * 1e6; a1.set_ylim(1.8 * lo, -0.9 * lo)
        a1.set_title("primary, binned", size=8); a1.set_xlabel("hours from mid-transit", size=7); a1.set_ylabel("ppm", size=7)
        a2 = fig.add_axes([0.56, 0.66, 0.40, 0.2]); ph2 = ((tm - t0) / P) % 1 - 0.5
        e2 = np.arange(-0.25 * P, 0.25 * P + D / 3, D / 3); bs = binned(ph2 * P, ym, wm, e2)     # the whole S2/S5 search range
        a2.plot(ph2[np.abs(ph2) < 0.25] * P * 24, ym[np.abs(ph2) < 0.25] * 1e6, ",", color="0.75")
        a2.errorbar(bs[:, 0] * 24, bs[:, 1] * 1e6, bs[:, 2] * 1e6, fmt="o", ms=3, color="k")
        a2.axhline(-sec_lim * 1e6, color="C1", lw=0.8, ls="--", label="3-sigma limit"); a2.axhline(0, color="0.5", lw=0.5)
        a2.axvline((best[0] - 0.5) * P * 24, color="C3", lw=0.6, ls=":", label=f"deepest dip, {best[1]:.1f} sigma")
        a2.set_ylim(a1.get_ylim()); a2.set_title("phases 0.25-0.75 (primary masked), same scale", size=8); a2.legend(fontsize=6)
        a2.set_xlabel("hours from phase 0.5", size=7)
        a3 = fig.add_axes([0.07, 0.40, 0.40, 0.2])
        for par, col in ((0, "C0"), (1, "C3")):
            mm = (epoch % 2 == par); b = binned(ph[mm] * P, y[mm], w[mm], e)
            a3.errorbar(b[:, 0] * 24, b[:, 1] * 1e6, b[:, 2] * 1e6, fmt="o", ms=3, color=col, label="even" if par == 0 else "odd")
        a3.legend(fontsize=6); a3.set_title("odd vs even transits", size=8); a3.set_xlabel("hours from mid-transit", size=7)
        if img:
            for j, (key, ttl) in enumerate((("oot", "direct image"), ("dif", "difference (out - in)"))):
                ax = fig.add_axes([0.53 + 0.235 * j, 0.40, 0.21, 0.2]); ax.imshow(img[key], origin="lower", cmap="viridis")
                ax.plot(img["x"], img["y"], "r+", ms=12, mew=1.5)
                if img["wcs"] is not None and neb:
                    for n_, g in enumerate(neb[:15], 1):
                        src = next(x for x in gt if x["source_id"] == g["source_id"])
                        gx, gy = img["wcs"].world_to_pixel_values(src["ra"], src["dec"])
                        if -0.5 < gx < img[key].shape[1] - 0.5 and -0.5 < gy < img[key].shape[0] - 0.5:
                            ax.plot(gx, gy, "wo", mfc="none", ms=6, mew=0.8); ax.text(gx + 0.3, gy + 0.3, str(n_), color="w", size=6)
                ax.set_title(f"S{img['sector']} {ttl}" + (f", {img['n']} transits" if key == "dif" else ""), size=7)
                ax.set_xticks([]); ax.set_yticks([])
            fig.text(0.53, 0.385, "red +: target; circles: Gaia DR3 sources that could cause it (table); 1 px = 21\"", size=6)
        y0 = 0.35; fig.text(0.05, y0, "Nearby sources that could cause the signal (Gaia DR3, within 2.5 arcmin)", size=8.5, weight="bold"); y0 -= 0.017
        fig.text(0.05, y0, "#   Gaia DR3 source_id        sep (\")   G      dG     eclipse depth needed", size=7, family="monospace"); y0 -= 0.014
        for n_, g in enumerate(neb[:15], 1):
            fig.text(0.05, y0, f"{n_:<3d} {g['source_id']:<24d} {g['sep_arcsec']:>7.1f}  {g['G']:>5.2f}  {g['dG']:>5.2f}   {100 * g['depth_needed']:.1f}%",
                     size=7, family="monospace"); y0 -= 0.0135
        if len(neb) > 15: fig.text(0.05, y0, f"... and {len(neb) - 15} more (in the JSON)", size=7); y0 -= 0.0135
        if not neb: fig.text(0.05, y0, "none: no Gaia DR3 source within 2.5 arcmin is bright enough" if gt else "Gaia did not answer", size=7)
        fig.text(0.05, 0.02, "Built by Vic from public TESS data (SPOC / TESScut, MAST) and Gaia DR3 (ESA). Reporting only; not a validation.", size=6)
        pdf.savefig(fig); plt.close(fig)
    json.dump(info, open(outdir / f"TIC{tic}_vetting_sheet.json", "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in info.items() if k != "neb"}, default=float)); print(len(neb), "NEB candidates")

if __name__ == "__main__":
    main()
