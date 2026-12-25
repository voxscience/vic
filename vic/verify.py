"""Independent verification of a lead, separate from the detection pipeline's own vetting.

1. Raw flux: is the dip present in SAP (simple aperture) flux, not only in PDC-corrected flux?
2. Inverted light curve: the strongest 'dip' found when the flux is flipped upside down (noise floor).
3. Each half of the data alone: is the signal significant in both?
4. Per-transit table: depth of each individual transit and distance to flagged spacecraft events.
5. Difference imaging on the TESS target pixel files: does the dimming come from the target's pixels?
Every input file is listed with its SHA-256 so anyone can confirm they analysed the same data."""
import io, json, hashlib, numpy as np, pandas as pd
from astropy.io import fits
from concurrent.futures import ThreadPoolExecutor
from .fetch import plan, _get, DL, _SECTORS
from . import fetch
from .prep import binlc, detrend
from .bls_gpu import search, sde
from .vet import box_fit, step
from .config import SWITCHES
from .prep import redetrend

def _lc_from_blob(blob, sector, kind, use="PDCSAP_FLUX"):
    with fits.open(io.BytesIO(blob), memmap=False) as h:
        d = h[1].data
        t = np.asarray(d["TIME"], float); f = np.asarray(d[use], float); e = np.asarray(d[use + "_ERR"], float)
        q = np.asarray(d["QUALITY"], int); crowd = h[1].header.get("CROWDSAP", 1.0) or 1.0
    ok = np.isfinite(t) & np.isfinite(f) & np.isfinite(e) & (f > 0)
    good = ok & (q == 0)
    med = np.median(f[good]) if good.any() else np.nan
    return dict(t=t[good], f=f[good] / med, e=e[good] / med, cx=np.zeros(good.sum()), cy=np.zeros(good.sum()),
                sector=np.full(good.sum(), sector, np.int16), flagged_t=t[ok & (q & (32 | 128 | 1024)) > 0], crowd=crowd)

def _combine(parts):
    cat = {k: np.concatenate([p[k] for p in parts]) for k in ("t", "f", "e", "cx", "cy", "sector")}
    o = np.argsort(cat["t"]); return {k: v[o] for k, v in cat.items()}

def diff_image(blob, P, t0, T14):
    """Per-sector difference image (out-of-transit minus in-transit) and centroid offset from the target."""
    with fits.open(io.BytesIO(blob), memmap=False) as h:
        d = h[1].data; t = np.asarray(d["TIME"], float); F = np.asarray(d["FLUX"], float); q = np.asarray(d["QUALITY"], int)
        # Target pixel from the target's sky position and the image WCS (aperture extension), not the brightest pixel:
        # a brighter neighbour in the stamp would otherwise be taken for the target (2026-12-14, TIC 29778632).
        wpos = None; cd = None
        try:
            from astropy.wcs import WCS
            ra, dec = float(h[0].header["RA_OBJ"]), float(h[0].header["DEC_OBJ"])
            wcs_ = WCS(h[2].header).celestial
            wx, wy = wcs_.world_to_pixel_values(ra, dec)
            if np.isfinite(wx) and np.isfinite(wy): wpos = (float(wx), float(wy))
            # pixel -> sky (east, north) in arcsec per pixel, so offsets from sectors on different cameras/CCDs, whose pixel axes
            # point different ways on the sky, can be combined (0077 amendment 8; Twicken et al. 2018 sec. 3.4 combine in sky frame)
            cd = (3600.0 * wcs_.pixel_scale_matrix).tolist()
        except Exception:
            wpos = None
    return diff_arrays(t, F, q, wpos, cd, P, t0, T14)


def diff_arrays(t, F, q, wpos, cd, P, t0, T14):
    """diff_image on arrays: t (BTJD at the target), F (cadence x row x col), q (quality, 0 = good), wpos (target pixel x, y or
    None), cd (pixel -> arcsec east/north matrix or None). Used for 2-minute target pixel files and for TESScut FFI cutouts."""
    ok = np.isfinite(t) & (q == 0) & np.all(np.isfinite(F.reshape(len(F), -1)), axis=1)
    t, F = t[ok], F[ok]
    ph = (((t - t0) / P + 0.5) % 1 - 0.5) * P
    inn = np.abs(ph) < 0.35 * T14
    out = (np.abs(ph) > 0.75 * T14) & (np.abs(ph) < 2.0 * T14)
    if inn.sum() < 10 or out.sum() < 20:
        return None
    oot = np.median(F[out], axis=0)
    # One difference image per transit (its own flanking out-of-transit cadences minus its in-transit cadences), then their mean
    # (Twicken et al. 2018 sec. 3.4.1; Bryson et al. 2013). Fixed 2026-12-23: pooling all cadences of a sector into one median
    # mixed pointings that drift ~0.2 px between transits; the motion dipole (100-180 e/s per pixel on TOI-172) swamped a ~6 e/s
    # transit and demoted 4 confirmed planets in calibration 0058.
    ep = np.round((t - t0) / P); difs = []; res = []; oots = []; n_in = n_out = 0
    for e in np.unique(ep[inn]):
        ie = inn & (ep == e); oe = out & (ep == e)
        if ie.sum() >= 3 and oe.sum() >= 6:
            m = F[oe].mean(axis=0); difs.append(m - F[ie].mean(axis=0)); res.append(F[oe] - m); oots.append(m)
            n_in += int(ie.sum()); n_out += int(oe.sum())
    if not difs: return None
    difs = np.asarray(difs); dif = difs.mean(axis=0); res = np.concatenate(res)
    # noise per pixel: the larger of the propagated scatter (about each transit's own out-of-transit mean, so pointing drift between
    # transits does not count as noise) and the transit-to-transit scatter of the difference images (>= 3 transits)
    k = len(difs)
    noise = 1.4826 * np.median(np.abs(res), axis=0) * np.sqrt(1 / max(n_in, 1) + 1 / max(n_out, 1))
    if k >= 3: noise = np.maximum(noise, difs.std(axis=0, ddof=1) / np.sqrt(k))
    yy, xx = np.indices(oot.shape)
    def cen(img):
        w = np.clip(img, 0, None); s = w.sum()
        return (np.nan, np.nan) if s <= 0 else ((w * xx).sum() / s, (w * yy).sum() / s)
    # target position: from the WCS when available (target_from = "wcs"); otherwise the brightest pixel
    # (target_from = "brightest_pixel", which the evidence standard does not accept for GOLD).
    ny, nx = oot.shape
    if wpos is not None and 0 <= wpos[0] < nx and 0 <= wpos[1] < ny:
        tx, ty = wpos; px, py = int(round(tx)), int(round(ty)); src = "wcs"
        sl = (slice(max(py - 1, 0), py + 2), slice(max(px - 1, 0), px + 2))
    else:
        py, px = np.unravel_index(np.nanargmax(oot), oot.shape); src = "brightest_pixel"
        sl = (slice(max(py - 1, 0), py + 2), slice(max(px - 1, 0), px + 2))
        w = oot[sl]; tx = (w * xx[sl]).sum() / w.sum(); ty = (w * yy[sl]).sum() / w.sum()
    dsl = dif[sl]; dx = (np.clip(dsl, 0, None) * xx[sl]).sum() / max(np.clip(dsl, 0, None).sum(), 1e-9)
    dy = (np.clip(dsl, 0, None) * yy[sl]).sum() / max(np.clip(dsl, 0, None).sum(), 1e-9)
    peak_dif = np.unravel_index(np.nanargmax(dif / np.where(noise > 0, noise, np.inf)), dif.shape)
    snr = float(dif[sl].sum() / np.sqrt((noise[sl] ** 2).sum()))
    # 0077: the difference signal around its own peak (a source off the target has little signal in the target's 3x3 box) and how
    # far that peak lies from the target (Thompson et al. 2018 app. A.5.1 resolved case: brightest difference pixel > 1.5 px away)
    pk = (slice(max(peak_dif[0] - 1, 0), peak_dif[0] + 2), slice(max(peak_dif[1] - 1, 0), peak_dif[1] + 2))
    snr_peak = float(dif[pk].sum() / np.sqrt((noise[pk] ** 2).sum())); peak_dist = float(np.hypot(peak_dif[1] - tx, peak_dif[0] - ty))
    # 0077 amendment 5: centroid of the difference image in a 3x3 window on its own peak (not on the target), relative to the target:
    # the location of the varying source (Twicken et al. 2018 sec. 3.4 fit the difference image itself; this is the moment form)
    wp = np.clip(dif[pk], 0, None); sp = wp.sum()
    dxp, dyp = ((float((wp * xx[pk]).sum() / sp - tx), float((wp * yy[pk]).sum() / sp - ty)) if sp > 0 else (np.nan, np.nan))
    # v3: the source window is whichever 3x3 window has the higher summed SNR, the target's or the peak pixel's (a single noisy
    # pixel can out-rank the target's box), and the out-of-transit photocentre gives a second reference (Thompson et al. 2018 app.
    # A.5.1 do not fail a target on the catalogue position alone)
    if snr >= snr_peak: dxs, dys, snr_s = dx - tx, dy - ty, snr
    else: dxs, dys, snr_s = dxp, dyp, snr_peak
    wo = np.clip(oot[sl], 0, None); so = wo.sum()
    dxo, dyo = ((float((wo * xx[sl]).sum() / so - tx), float((wo * yy[sl]).sum() / so - ty)) if so > 0 else (0.0, 0.0))
    # 0082 aperture-size depth test (LATTE, Eisner et al. 2021 sec. 3; TFOP SG1 practice): the fractional depth in circular apertures
    # of growing radius around the target. On target, the depth stays flat or falls (more neighbour light dilutes it); a source
    # off the target makes it grow, as the larger aperture takes in more of the varying star. Per transit, so pointing drift and the
    # correlation of nested apertures are handled by the transit-to-transit scatter.
    rr = np.hypot(xx - tx, yy - ty); radii = (1.0, 1.5, 2.0, 2.5, 3.0); apd = []
    for dfe, me in zip(difs, oots):
        row = []
        for rad in radii:
            a = rr <= rad; fo = me[a].sum(); row.append(float(dfe[a].sum() / fo) if fo > 0 else np.nan)
        apd.append(row)
    apd = np.asarray(apd)
    return dict(offset_px=float(np.hypot(dx - tx, dy - ty)), dx=float(dx - tx), dy=float(dy - ty), snr=snr, ap_radii=radii, ap_depths=apd,
                peak_on_target=bool(abs(peak_dif[0] - py) <= 1 and abs(peak_dif[1] - px) <= 1),
                dif=dif, oot=oot, n_in=int(n_in), n_transits=int(len(difs)), snr_peak=snr_peak, peak_dist_px=peak_dist, dx_peak=dxp, dy_peak=dyp, dx_src=float(dxs), dy_src=float(dys), snr_src=float(snr_s), dx_oot=dxo, dy_oot=dyo, target_from=src, target_xy=(float(tx), float(ty)), cd=cd,
                brightest_xy=tuple(int(v) for v in np.unravel_index(np.nanargmax(oot), oot.shape)[::-1]))

def di_row(s, r):
    """One sector's stored difference-image record (verification.json diff_image)."""
    return dict(sector=s, offset_arcsec=round(r["offset_px"] * 21, 1), dx_px=round(r["dx"], 3), dy_px=round(r["dy"], 3),
                   diff_snr=round(r["snr"], 2), peak_on_target=r["peak_on_target"], target_from=r["target_from"],
                   snr_peak=round(r["snr_peak"], 2), peak_dist_px=round(r["peak_dist_px"], 2),
                   dx_peak=round(r["dx_peak"], 3), dy_peak=round(r["dy_peak"], 3), dx_src=round(r["dx_src"], 3), dy_src=round(r["dy_src"], 3),
                   ap_small=[round(float(x), 7) for x in r["ap_depths"][:, 0]], ap_large=[round(float(x), 7) for x in r["ap_depths"][:, 3]],
                   cd=[[round(v, 4) for v in row_] for row_ in r["cd"]] if r.get("cd") else None,
                   snr_src=round(r["snr_src"], 2), dx_oot=round(r["dx_oot"], 3), dy_oot=round(r["dy_oot"], 3),
                   target_xy=[round(v, 2) for v in r["target_xy"]], brightest_xy=list(r["brightest_xy"]))


def run(tic, ra, dec, sectors, P, t0_btjd, T14_d, depth, rho, out_dir, mask_known=None):
    fetch._SECTORS = None
    plist = plan(tic, ra, dec, sectors)
    with ThreadPoolExecutor(12) as pool:
        blobs = list(pool.map(lambda x: (x[0], x[1], x[2], _get(x[2])), plist))
    blobs = [b for b in blobs if b[3] is not None]
    files = [dict(sector=s, kind=k, url=(u if u.startswith("http") else DL + u), sha256=hashlib.sha256(b).hexdigest(), bytes=len(b))
             for s, k, u, b in blobs]
    res = dict(tic=tic, input_files=files)
    # 1. PDCSAP vs SAP
    for use in ("PDCSAP_FLUX", "SAP_FLUX"):
        parts = [_lc_from_blob(b, s, k, use) for s, k, u, b in blobs]
        parts = [p for p in parts if len(p["t"]) > 100]
        d = detrend(binlc(_combine(parts)))
        if SWITCHES.get("review_redetrend"): d = redetrend(d, P, t0_btjd, T14_d)      # decision 0033
        fit = box_fit(d["t"], d["r"], 1 / d["sig"] ** 2, P, t0_btjd, T14_d)
        crowd = np.median([p["crowd"] for p in parts])
        res[use] = dict(depth_ppm=float(fit["depth"] * 1e6), snr=float(fit["depth"] / fit["err"]),
                        depth_ppm_crowding_corrected=float(fit["depth"] * 1e6 / crowd) if use == "SAP_FLUX" else None)
        if use == "PDCSAP_FLUX":
            pdc, flagged = d, np.concatenate([p["flagged_t"] for p in parts])
    d = pdc
    res["masked_known_objects"] = []
    for k in (mask_known or []):
        from .vet import mask
        d = mask(d, k["period"], k["epoch"] - 2457000, k["dur_h"] / 24, 2.0)
        res["masked_known_objects"].append(k["label"])
    if mask_known:   # re-measure the candidate with known transits removed
        fit = box_fit(d["t"], d["r"], 1 / d["sig"] ** 2, P, t0_btjd, T14_d)
        res["PDCSAP_FLUX_known_masked"] = dict(depth_ppm=float(fit["depth"] * 1e6), snr=float(fit["depth"] / fit["err"]))
    w = 1 / d["sig"] ** 2
    # 2. inverted light curve: run the same GPU search on -flux
    y = -(d["r"] - np.average(d["r"], weights=w))
    o = search(d["t"], y, w, rho, 0.5, 100, 2); s, z = sde(o["power"])
    res["inverted_max_snr"] = float(s.max()); res["inverted_max_sde"] = float(z.max())
    # 3. halves
    mid = np.median(d["t"])
    for name, m in (("first_half", d["t"] < mid), ("second_half", d["t"] >= mid)):
        f = box_fit(d["t"][m], d["r"][m], w[m], P, t0_btjd, T14_d)
        res[name] = dict(depth_ppm=float(f["depth"] * 1e6), snr=float(f["depth"] / f["err"]) if np.isfinite(f["err"]) else 0.0)
    # 4. per-transit
    ep = np.round((d["t"] - t0_btjd) / P).astype(int); dt = step(d)
    rows = []
    for e in np.unique(ep):
        tc = t0_btjd + e * P
        m = ep == e; inn = m & (np.abs(d["t"] - tc) < T14_d / 2); near = m & (np.abs(d["t"] - tc) > T14_d) & (np.abs(d["t"] - tc) < 3 * T14_d)
        if inn.sum() == 0 or inn.sum() < 0.5 * T14_d / np.median(dt[inn]) or near.sum() < 3: continue
        a = w[inn].sum(); dep = np.average(d["r"][near], weights=w[near]) - np.average(d["r"][inn], weights=w[inn])
        dmin = float(np.min(np.abs(flagged - tc)) * 24) if len(flagged) else 999.0
        rows.append(dict(epoch=int(e), t_mid_bjd=round(tc + 2457000, 4), sector=int(np.median(d["sector"][inn])),
                         depth_ppm=round(dep * 1e6, 1), snr=round(dep * np.sqrt(a), 2), hours_to_flagged_event=round(dmin, 1)))
    pt = pd.DataFrame(rows); pt.to_csv(out_dir / "per_transit.csv", index=False)
    res["per_transit"] = dict(n=len(pt), n_positive=int((pt.depth_ppm > 0).sum()) if len(pt) else 0,
                              median_snr=float(pt.snr.median()) if len(pt) else 0, max_share=float((pt.snr.clip(lower=0) ** 2).max() / max((pt.snr.clip(lower=0) ** 2).sum(), 1e-9)) if len(pt) else 1,
                              near_flagged_events=int((pt.hours_to_flagged_event < T14_d * 24).sum()) if len(pt) else 0)
    # 5. difference imaging on 2-minute target pixel files
    k = fetch._SECTORS
    tp = []
    for s, kind, u, b in blobs:
        if kind != "2min" or s not in k: continue
        tp.append((s, f"mast:TESS/product/tess{k[s]['ts']}-s{s:04d}-{tic:016d}-{k[s]['scid']}-s_tp.fits"))
    tp = tp[:14]
    with ThreadPoolExecutor(6) as pool:
        tblobs = list(pool.map(lambda x: (x[0], x[1], _get(x[1])), tp))
    di = []; best = None
    for s, u, b in tblobs:
        if b is None: continue
        res["input_files"].append(dict(sector=s, kind="tpf", url=DL + u, sha256=hashlib.sha256(b).hexdigest(), bytes=len(b)))
        r = diff_image(b, P, t0_btjd, T14_d)
        if r:
            di.append(di_row(s, r))
            if best is None or r["snr"] > best[1]["snr"]: best = (s, r)
    res["diff_image"] = di
    res["diff_image_0077"] = diff_verdict_v3(di)       # recorded always (v3, 0077 amendment 6); decides only with switch diffimg_rule_0077 (deep.py)
    res["aperture_0082"] = aperture_verdict(di)        # decision 0082: reporting only
    if di:
        dd = pd.DataFrame(di)
        use = dd[dd.diff_snr >= 3]          # a centroid of a difference image below ~3 sigma is meaningless
        res["diff_image_sectors_usable"] = f"{len(use)}/{len(dd)} (difference-image SNR >= 3)"
        if len(use):
            # per-axis centroid error ~ PSF width (~1 px) / difference-image SNR
            err = 1.0 / use.diff_snr; wts = 1 / err**2
            mx = np.average(use.dx_px, weights=wts); my = np.average(use.dy_px, weights=wts); e = 1 / np.sqrt(wts.sum())
            res["diff_image_mean_offset_arcsec"] = round(float(np.hypot(mx, my) * 21), 1)
            res["diff_image_offset_err_arcsec"] = round(float(e * 21), 1)
            res["diff_image_offset_sigma"] = round(float(np.hypot(mx, my) / e), 2)
            res["diff_image_sectors_peak_on_target"] = f"{int(use.peak_on_target.sum())}/{len(use)}"
            res["diff_image_target_from"] = "wcs" if (use.target_from == "wcs").all() else "brightest_pixel"
        else:
            res["diff_image_mean_offset_arcsec"] = None
            res["diff_image_note"] = "inconclusive: signal too weak per sector for pixel-level localisation"
    if best:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        s, r = best
        fig, ax = plt.subplots(1, 2, figsize=(8, 4), dpi=90)
        ax[0].imshow(r["oot"], origin="lower"); ax[0].set_title(f"TIC {tic} sector {s}: direct image", fontsize=8)
        ax[1].imshow(r["dif"], origin="lower"); ax[1].set_title("difference (out - in transit)", fontsize=8)
        for a in ax:
            a.plot(*r["target_xy"], "r+", ms=14, mew=2, label=f"target ({r['target_from']})")
            a.plot(*r["brightest_xy"], "wx", ms=8, label="brightest pixel")
        ax[0].legend(fontsize=7, loc="upper right")
        fig.tight_layout(); fig.savefig(out_dir / "difference_image.png"); plt.close(fig)
    (out_dir / "verification.json").write_text(json.dumps(res, indent=1, default=float))
    return res

SIGMA0_ARCSEC = 2.5      # 0077: TESS systematic centroid floor (SPOC DV: offsets under 7.5" never 3-sigma; Twicken+2018, Guerrero+2021 5.1.2)
TMAG_SAT = 7.5           # 0077: centroid methods invalid for saturated stars (Bryson+2013 sec. 5; saturation near Tmag 7.5)


def diff_verdict(di, tmag=None):
    """Decision 0077: combine per-sector difference-image offsets into on_target / off_target / inconclusive.
    Good sectors: SNR >= 7. Inconclusive if saturated, fewer than 2 good sectors (unless one has SNR >= 15), or no peak on target
    in any good sector. Offset error: inverse-variance mean with per-axis error 1 px / SNR, plus 2.5" in quadrature. Off target only
    if (> 3 sigma and >= 10.5") or (> 4 sigma and >= 5.3"), and the per-sector offsets point the same way (mean resultant >= 0.5)."""
    out = dict(rule="0077", sigma0_arcsec=SIGMA0_ARCSEC)
    if tmag is not None and np.isfinite(tmag) and tmag < TMAG_SAT:
        return dict(out, verdict="inconclusive", why=f"Tmag {tmag:.1f} < {TMAG_SAT}: saturated")
    # resolved case: the difference signal peaks > 1.5 px (31") from the target in >= 2/3 of the sectors where it is strong (SNR >= 7),
    # in >= 2 such sectors or 1 with SNR >= 15
    r = [x for x in di if (x.get("snr_peak") or 0) >= 7]
    far = [x for x in r if (x.get("peak_dist_px") or 0) > 1.5]
    if r and len(far) >= 2 / 3 * len(r) and (len(far) >= 2 or any(x["snr_peak"] >= 15 for x in far)):
        return dict(out, verdict="off_target", why=f"difference signal peaks > 1.5 px from the target in {len(far)}/{len(r)} strong sectors",
                    resolved=True)
    g = [x for x in di if x["diff_snr"] >= 7]
    if len(g) < 2 and not any(x["diff_snr"] >= 15 for x in g):
        return dict(out, verdict="inconclusive", why=f"{len(g)} sector(s) with difference-image SNR >= 7 at the target")
    w = np.array([x["diff_snr"] ** 2 for x in g]); dx = np.array([x["dx_px"] for x in g]); dy = np.array([x["dy_px"] for x in g])
    mx, my = np.average(dx, weights=w), np.average(dy, weights=w); e_px = 1 / np.sqrt(w.sum())
    off = float(np.hypot(mx, my) * 21); err = float(np.hypot(e_px * 21, SIGMA0_ARCSEC)); sig = off / err
    ang = np.arctan2(dy, dx); coh = float(np.hypot(np.cos(ang).mean(), np.sin(ang).mean())) if len(g) > 1 else 1.0
    out.update(offset_arcsec=round(off, 1), err_arcsec=round(err, 1), sigma=round(sig, 2), coherence=round(coh, 2), n_good=len(g))
    if not any(x.get("peak_on_target") for x in g) and off < 10.5:
        return dict(out, verdict="inconclusive", why="difference peak off target but centroid offset small: crowded or inverted image")
    big = (sig > 3 and off >= 10.5) or (sig > 4 and off >= 5.3)
    if big and coh >= 0.5:
        return dict(out, verdict="off_target", why=f"offset {off:.1f}\" ({sig:.1f} sigma with floor), consistent direction")
    return dict(out, verdict="on_target", why=f"offset {off:.1f}\" ({sig:.1f} sigma with floor)")

def diff_verdict_v2(di, tmag=None):
    """Decision 0077 amendment 5: sectors are combined before any SNR gate (each sector alone was often below SNR 7), and the offset is
    the difference image's own centroid (window on its peak) relative to the target. Uses sectors with SNR >= 3 around the peak;
    inconclusive if saturated or the combined SNR (root-sum-square) < 7. Error per axis 1 px / SNR, inverse-variance mean, 2.5"
    floor. Off target if (> 3 sigma and >= 10.5") or (> 4 sigma and >= 5.3"), directions coherent (mean resultant >= 0.5)."""
    out = dict(rule="0077v2", sigma0_arcsec=SIGMA0_ARCSEC)
    if tmag is not None and np.isfinite(tmag) and tmag < TMAG_SAT:
        return dict(out, verdict="inconclusive", why=f"Tmag {tmag:.1f} < {TMAG_SAT}: saturated")
    g = [x for x in di if (x.get("snr_peak") or 0) >= 3 and np.isfinite(x.get("dx_peak", np.nan)) and np.isfinite(x.get("dy_peak", np.nan))]
    tot = float(np.sqrt(sum(x["snr_peak"] ** 2 for x in g)))
    if tot < 7: return dict(out, verdict="inconclusive", why=f"combined difference-image SNR {tot:.1f} < 7 ({len(g)} sectors with SNR >= 3)")
    w = np.array([x["snr_peak"] ** 2 for x in g]); dx = np.array([x["dx_peak"] for x in g]); dy = np.array([x["dy_peak"] for x in g])
    mx, my = np.average(dx, weights=w), np.average(dy, weights=w); e_px = 1 / np.sqrt(w.sum())
    off = float(np.hypot(mx, my) * 21); err = float(np.hypot(e_px * 21, SIGMA0_ARCSEC)); sig = off / err
    ang = np.arctan2(dy, dx); coh = float(np.hypot(np.cos(ang).mean(), np.sin(ang).mean())) if len(g) > 1 else 1.0
    out.update(offset_arcsec=round(off, 1), err_arcsec=round(err, 1), sigma=round(sig, 2), coherence=round(coh, 2), n_used=len(g), snr_comb=round(tot, 1))
    if ((sig > 3 and off >= 10.5) or (sig > 4 and off >= 5.3)) and coh >= 0.5:
        return dict(out, verdict="off_target", why=f"source {off:.1f}\" from target ({sig:.1f} sigma with floor), consistent direction")
    return dict(out, verdict="on_target", why=f"source {off:.1f}\" from target ({sig:.1f} sigma with floor)")

def diff_verdict_v3(di, tmag=None):
    """Decision 0077 amendment 6 (v3): as v2, but per sector the source window is the target's or the peak's 3x3 box, whichever has
    the higher SNR; the error of the combined offset is the larger of the formal error and the scatter of the per-sector offsets
    (>= 3 sectors); off target only if the offset exceeds the thresholds from BOTH the target's catalogue (WCS) position and the
    out-of-transit photocentre."""
    out = dict(rule="0077v3", sigma0_arcsec=SIGMA0_ARCSEC)
    if tmag is not None and np.isfinite(tmag) and tmag < TMAG_SAT:
        return dict(out, verdict="inconclusive", why=f"Tmag {tmag:.1f} < {TMAG_SAT}: saturated")
    g = [x for x in di if (x.get("snr_src") or 0) >= 3 and np.isfinite(x.get("dx_src", np.nan))]
    tot = float(np.sqrt(sum(x["snr_src"] ** 2 for x in g)))
    if tot < 7: return dict(out, verdict="inconclusive", why=f"combined difference-image SNR {tot:.1f} < 7 ({len(g)} sectors with SNR >= 3)")
    w = np.array([x["snr_src"] ** 2 for x in g]); res = {}
    sky = all(x.get("cd") for x in g)        # amendment 8: combine in the sky frame (east, north) when every sector has its WCS
    def to_sky(x, ddx, ddy):
        if not sky: return ddx, ddy
        m = np.asarray(x["cd"], float) / 21.0; e_, n_ = m @ np.array([ddx, ddy]); return float(e_), float(n_)
    out["frame"] = "sky (east, north), in 21-arcsec units" if sky else "pixel (sectors' own axes)"
    for ref, (kx, ky) in (("wcs", (0, 0)), ("oot", ("dx_oot", "dy_oot"))):
        pr = [to_sky(x, x["dx_src"] - (x.get(kx, 0) if kx else 0), x["dy_src"] - (x.get(ky, 0) if ky else 0)) for x in g]
        dx = np.array([a for a, _ in pr]); dy = np.array([b for _, b in pr])
        mx, my = np.average(dx, weights=w), np.average(dy, weights=w); e_px = 1 / np.sqrt(w.sum())
        ex = ey = e_px                                 # per-axis error of the source position (px), for the error ellipse on the sheet
        if len(g) >= 3:
            e_px = max(e_px, float(np.hypot(np.std(dx, ddof=1), np.std(dy, ddof=1)) / np.sqrt(2 * len(g))))
            ex = max(ex, float(np.std(dx, ddof=1) / np.sqrt(len(g)))); ey = max(ey, float(np.std(dy, ddof=1) / np.sqrt(len(g))))
        off = float(np.hypot(mx, my) * 21); err = float(np.hypot(e_px * 21, SIGMA0_ARCSEC)); sig = off / err
        ang = np.arctan2(dy, dx); coh = float(np.hypot(np.cos(ang).mean(), np.sin(ang).mean())) if len(g) > 1 else 1.0
        res[ref] = dict(offset_arcsec=round(off, 1), sigma=round(sig, 2), coherence=round(coh, 2), dx_px=round(float(mx), 3), dy_px=round(float(my), 3),
                        ex_px=round(float(np.hypot(ex, SIGMA0_ARCSEC / 21)), 3), ey_px=round(float(np.hypot(ey, SIGMA0_ARCSEC / 21)), 3),
                        big=bool(((sig > 3 and off >= 10.5) or (sig > 4 and off >= 5.3)) and coh >= 0.5))
    out.update(ref=res, n_used=len(g), snr_comb=round(tot, 1), offset_arcsec=res["wcs"]["offset_arcsec"], sigma=res["wcs"]["sigma"])
    if res["wcs"]["big"] and res["oot"]["big"]:
        return dict(out, verdict="off_target", why=f"source {res['wcs']['offset_arcsec']}\" from target, {res['oot']['offset_arcsec']}\" from the photocentre")
    return dict(out, verdict="on_target", why=f"source {res['wcs']['offset_arcsec']}\" from target ({res['wcs']['sigma']} sigma), {res['oot']['offset_arcsec']}\" from the photocentre")


def aperture_verdict(di):
    """Decision 0082: per-transit depths in a 1-px and a 2.5-px radius aperture (all sectors). 'grows' when the large-aperture depth
    exceeds the small one by > 3 sigma (sigma from the transit-to-transit scatter of the difference, >= 4 transits) AND by more than
    25% of the small-aperture depth; 'flat' when measured and not growing; 'inconclusive' with < 4 transits or no transit detected
    at 3 sigma in either aperture (a source far off the target may leave nothing in the 1-px aperture: that is the clearest growth). Thresholds set from first principles before any measurement (decision 0082)."""
    s = np.array([x for d in di for x in (d.get("ap_small") or [])], float); l = np.array([x for d in di for x in (d.get("ap_large") or [])], float)
    ok = np.isfinite(s) & np.isfinite(l); s, l = s[ok], l[ok]; n = len(s)
    if n < 4: return dict(rule="0082", verdict="inconclusive", why=f"{n} transits with aperture depths (< 4)")
    ms, es = s.mean(), s.std(ddof=1) / np.sqrt(n); g = l - s; mg, eg = g.mean(), g.std(ddof=1) / np.sqrt(n)
    out = dict(rule="0082", n_transits=n, depth_small_ppm=round(ms * 1e6, 1), depth_large_ppm=round(l.mean() * 1e6, 1),
               growth_sigma=round(float(mg / eg) if eg > 0 else 0.0, 2), ratio=round(float(l.mean() / ms) if ms > 0 else np.nan, 3))
    ml, el = l.mean(), l.std(ddof=1) / np.sqrt(n)
    if not (ms > 3 * es or ml > 3 * el): return dict(out, verdict="inconclusive", why="no transit detected at 3 sigma in either aperture")
    if mg > 3 * eg and mg > 0.25 * abs(ms): return dict(out, verdict="grows", why=f"depth grows with aperture: x{out['ratio']} ({out['growth_sigma']} sigma)")
    return dict(out, verdict="flat", why=f"depth ratio large/small {out['ratio']} ({out['growth_sigma']} sigma)")
