import io, sys, requests, numpy as np
from astropy.io import fits
tic = 306363166; p = f"{tic:016d}"
P, t0 = 29.367580193078197, 2461301.169 - 2457000
for prov, url in (("QLP", f"https://archive.stsci.edu/hlsps/qlp/s0033/{p[0:4]}/{p[4:8]}/{p[8:12]}/{p[12:16]}/hlsp_qlp_tess_ffi_s0033-{p}_tess_v01_llc.fits"),
                  ("TESS-SPOC", f"https://archive.stsci.edu/hlsps/tess-spoc/s0033/target/{p[0:4]}/{p[4:8]}/{p[8:12]}/{p[12:16]}/hlsp_tess-spoc_tess_phot_{p}-s0033_tess_v1_lc.fits")):
    r = requests.get(url, timeout=120); print(prov, r.status_code, len(r.content))
    if r.status_code != 200: continue
    h = fits.open(io.BytesIO(r.content)); d = h[1].data; print(" columns:", d.names[:12])
    t = np.asarray(d["TIME"], float)
    col = "KSPSAP_FLUX" if "KSPSAP_FLUX" in d.names else "PDCSAP_FLUX"
    f = np.asarray(d[col], float); q = np.asarray(d["QUALITY"], int)
    ok = np.isfinite(t) & np.isfinite(f) & (q == 0); t, f = t[ok], f[ok] / np.nanmedian(f[ok])
    print(" time range", t.min(), t.max(), "points", len(t))
    for label, tc in (("TOI-4719 listed epoch", 2459201.745874 - 2457000),):
        m = np.abs(t - tc) < 0.06; near = (np.abs(t - tc) > 0.15) & (np.abs(t - tc) < 0.5)
        print(f" {label} {tc:.3f}: depth {(np.median(f[near]) - np.median(f[m]))*1e6:.0f} ppm (n={m.sum()})")
    n = np.round((t - t0) / P)
    for e in np.unique(n):
        for lab, off in (("our ephemeris", 0.0), ("our phase 0.5", 0.5)):
            tc = t0 + (e + off) * P
            m = np.abs(t - tc) < 0.06; near = (np.abs(t - tc) > 0.15) & (np.abs(t - tc) < 0.5)
            if m.sum() > 2 and near.sum() > 4:
                print(f" {lab} {tc:.3f}: depth {(np.median(f[near]) - np.median(f[m]))*1e6:.0f} ppm (n={m.sum()})")
    # strongest dip anywhere in the sector (3-h box)
    best = max(((np.median(f[(np.abs(t - c) > 0.15) & (np.abs(t - c) < 0.5)]) - np.median(f[np.abs(t - c) < 0.06]), c)
                for c in np.arange(t.min() + 0.5, t.max() - 0.5, 0.02) if (np.abs(t - c) < 0.06).sum() > 2), default=None)
    print(" deepest 3-h dip in sector:", best and (round(best[0] * 1e6), round(best[1] + 2457000, 3)))
