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
        wpos = None
        try:
            from astropy.wcs import WCS
            ra, dec = float(h[0].header["RA_OBJ"]), float(h[0].header["DEC_OBJ"])
            wx, wy = WCS(h[2].header).celestial.world_to_pixel_values(ra, dec)
            if np.isfinite(wx) and np.isfinite(wy): wpos = (float(wx), float(wy))
        except Exception:
            wpos = None
    ok = np.isfinite(t) & (q == 0) & np.all(np.isfinite(F.reshape(len(F), -1)), axis=1)
    t, F = t[ok], F[ok]
    ph = (((t - t0) / P + 0.5) % 1 - 0.5) * P
    inn = np.abs(ph) < 0.35 * T14
    out = (np.abs(ph) > 0.75 * T14) & (np.abs(ph) < 2.0 * T14)
    if inn.sum() < 10 or out.sum() < 20:
        return None
    oot = np.median(F[out], axis=0); dif = oot - np.median(F[inn], axis=0)
    # noise per pixel of the difference from out-of-transit scatter
    noise = 1.4826 * np.median(np.abs(F[out] - oot), axis=0) * np.sqrt(1 / inn.sum() + 1 / out.sum()) * 1.2533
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
    return dict(offset_px=float(np.hypot(dx - tx, dy - ty)), dx=float(dx - tx), dy=float(dy - ty), snr=snr,
                peak_on_target=bool(abs(peak_dif[0] - py) <= 1 and abs(peak_dif[1] - px) <= 1),
                dif=dif, oot=oot, n_in=int(inn.sum()), target_from=src, target_xy=(float(tx), float(ty)),
                brightest_xy=tuple(int(v) for v in np.unravel_index(np.nanargmax(oot), oot.shape)[::-1]))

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
            di.append(dict(sector=s, offset_arcsec=round(r["offset_px"] * 21, 1), dx_px=round(r["dx"], 3), dy_px=round(r["dy"], 3),
                           diff_snr=round(r["snr"], 2), peak_on_target=r["peak_on_target"], target_from=r["target_from"],
                           target_xy=[round(v, 2) for v in r["target_xy"]], brightest_xy=list(r["brightest_xy"])))
            if best is None or r["snr"] > best[1]["snr"]: best = (s, r)
    res["diff_image"] = di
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
