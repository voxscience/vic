"""Decision 0077, graded catch rate: pixel-level injection of nearby eclipsing binaries (simulated NEBs) into real TESS 2-minute target
pixel files, then the per-transit difference image and the 0077 verdict. The eclipse is a flux deficit with a Gaussian point-spread
function (sigma 0.85 px, an approximation of the TESS PRF core; the real PRF has wider wings, so catch rates at small separations are
optimistic) placed at a chosen separation and angle from the target; its amplitude is set so the transit seen in the target's 3x3
box has a chosen total SNR (default 15: a signal strong enough to reach the deep stage). Kepler did the same with pixel-level
transit injections (Christiansen et al. 2013).
Usage: neb_inject.py select <out_sample.json> | run <sample.json> <out.jsonl> <shard> <nshards> | report <out.jsonl>"""
import sys, os, io, json, time, hashlib, sqlite3, pathlib as _p, numpy as np
sys.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
SEPS_PX = (0.5, 1.0, 1.5, 2.0, 3.0)
PSF_SIG = 0.85


def select_b(out):
    """Draw b (the A5 hosts of draw a are mostly full-frame-only stars without target pixel files: 89 of 100 failed). 100 hosts from
    the targets table with 2-minute sectors, no known TOI, Tmag 8-13, not in any earlier sample; seed 20261232."""
    import sqlite3, os
    H = _p.Path(__file__).resolve().parents[1] / "ops" / "calibration"; excl = set()
    for f in os.listdir(H):
        if f.endswith(".preregistered.json"): excl |= {int(x["tic"]) for x in json.load(open(H / f)).get("sample", []) if "tic" in x}
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    rows = [r for r in live.execute("SELECT tic, tmag FROM targets WHERE sectors IS NOT NULL AND sectors != '' AND (known_toi IS NULL OR known_toi IN ('0', '')) "
                                    "AND tmag BETWEEN 8 AND 13 ORDER BY tic") if r[0] not in excl]
    rng = np.random.default_rng(20261232); hosts = [rows[i] for i in rng.permutation(len(rows))[:100]]
    S = []
    for tic, tmag in hosts:
        for s in SEPS_PX:
            S.append(dict(tic=int(tic), tmag=tmag, sep_px=s, angle=float(rng.uniform(0, 2 * np.pi)),
                          period=float(rng.uniform(1, 10)), dur_h=float(rng.uniform(2, 5)), phase=float(rng.uniform(0, 1)), snr_target=15.0))
    doc = dict(test="C2-NEB-INJECT", decision="0077", created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               population=f"draw b: 100 hosts with 2-minute data, no known TOI, Tmag 8-13, not in earlier samples (of {len(rows)}; seed 20261232) x separations 0.5-3 px; P 1-10 d, T14 2-5 h, target-box SNR 15",
               criterion="0077 off_target share by separation; graded: lower 95% (Wilson) >= 70% for separations >= 1 px (21\")", sample=S)
    s = json.dumps(doc, indent=1, sort_keys=True); open(out, "w").write(s); _p.Path(out).chmod(0o444)
    print(len(S), "injections; sha256", hashlib.sha256(s.encode()).hexdigest())


def select_c(out):
    """Draw c (judges 0077 amendment 5; draw b became development). Same rules as draw b. (Draw b note: the A5 hosts of draw a are mostly full-frame-only stars without target pixel files: 89 of 100 failed). 100 hosts from
    the targets table with 2-minute sectors, no known TOI, Tmag 8-13, not in any earlier sample; seed 20261233."""
    import sqlite3, os
    H = _p.Path(__file__).resolve().parents[1] / "ops" / "calibration"; excl = set()
    for f in os.listdir(H):
        if f.endswith(".preregistered.json"): excl |= {int(x["tic"]) for x in json.load(open(H / f)).get("sample", []) if "tic" in x}
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    rows = [r for r in live.execute("SELECT tic, tmag FROM targets WHERE sectors IS NOT NULL AND sectors != '' AND (known_toi IS NULL OR known_toi IN ('0', '')) "
                                    "AND tmag BETWEEN 8 AND 13 ORDER BY tic") if r[0] not in excl]
    rng = np.random.default_rng(20261233); hosts = [rows[i] for i in rng.permutation(len(rows))[:100]]
    S = []
    for tic, tmag in hosts:
        for s in SEPS_PX:
            S.append(dict(tic=int(tic), tmag=tmag, sep_px=s, angle=float(rng.uniform(0, 2 * np.pi)),
                          period=float(rng.uniform(1, 10)), dur_h=float(rng.uniform(2, 5)), phase=float(rng.uniform(0, 1)), snr_target=15.0))
    doc = dict(test="C2-NEB-INJECT", decision="0077", created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               population=f"draw c: 100 hosts with 2-minute data, no known TOI, Tmag 8-13, not in earlier samples (of {len(rows)}; seed 20261233) x separations 0.5-3 px; P 1-10 d, T14 2-5 h, target-box SNR 15",
               criterion="0077 off_target share by separation; graded: lower 95% (Wilson) >= 70% for separations >= 1 px (21\")", sample=S)
    s = json.dumps(doc, indent=1, sort_keys=True); open(out, "w").write(s); _p.Path(out).chmod(0o444)
    print(len(S), "injections; sha256", hashlib.sha256(s.encode()).hexdigest())


def select_d(out):
    """Draw d (judges 0077 amendment 6, v3; draws b and c became development). Same rules as draw b. (Draw b note: the A5 hosts of draw a are mostly full-frame-only stars without target pixel files: 89 of 100 failed). 100 hosts from
    the targets table with 2-minute sectors, no known TOI, Tmag 8-13, not in any earlier sample; seed 20261234."""
    import sqlite3, os
    H = _p.Path(__file__).resolve().parents[1] / "ops" / "calibration"; excl = set()
    for f in os.listdir(H):
        if f.endswith(".preregistered.json"): excl |= {int(x["tic"]) for x in json.load(open(H / f)).get("sample", []) if "tic" in x}
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    rows = [r for r in live.execute("SELECT tic, tmag FROM targets WHERE sectors IS NOT NULL AND sectors != '' AND (known_toi IS NULL OR known_toi IN ('0', '')) "
                                    "AND tmag BETWEEN 8 AND 13 ORDER BY tic") if r[0] not in excl]
    rng = np.random.default_rng(20261234); hosts = [rows[i] for i in rng.permutation(len(rows))[:100]]
    S = []
    for tic, tmag in hosts:
        for s in SEPS_PX:
            S.append(dict(tic=int(tic), tmag=tmag, sep_px=s, angle=float(rng.uniform(0, 2 * np.pi)),
                          period=float(rng.uniform(1, 10)), dur_h=float(rng.uniform(2, 5)), phase=float(rng.uniform(0, 1)), snr_target=15.0))
    doc = dict(test="C2-NEB-INJECT", decision="0077", created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               population=f"draw d: 100 hosts with 2-minute data, no known TOI, Tmag 8-13, not in earlier samples (of {len(rows)}; seed 20261234) x separations 0.5-3 px; P 1-10 d, T14 2-5 h, target-box SNR 15",
               criterion="0077 off_target share by separation; graded: lower 95% (Wilson) >= 70% for separations >= 1 px (21\")", sample=S)
    s = json.dumps(doc, indent=1, sort_keys=True); open(out, "w").write(s); _p.Path(out).chmod(0o444)
    print(len(S), "injections; sha256", hashlib.sha256(s.encode()).hexdigest())


def select_e(out):
    """Draw e (judges decision 0082, the aperture-size depth test). Same rules as draw b. (Draw b note: the A5 hosts of draw a are mostly full-frame-only stars without target pixel files: 89 of 100 failed). 100 hosts from
    the targets table with 2-minute sectors, no known TOI, Tmag 8-13, not in any earlier sample; seed 20261235."""
    import sqlite3, os
    H = _p.Path(__file__).resolve().parents[1] / "ops" / "calibration"; excl = set()
    for f in os.listdir(H):
        if f.endswith(".preregistered.json"): excl |= {int(x["tic"]) for x in json.load(open(H / f)).get("sample", []) if "tic" in x}
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    rows = [r for r in live.execute("SELECT tic, tmag FROM targets WHERE sectors IS NOT NULL AND sectors != '' AND (known_toi IS NULL OR known_toi IN ('0', '')) "
                                    "AND tmag BETWEEN 8 AND 13 ORDER BY tic") if r[0] not in excl]
    rng = np.random.default_rng(20261235); hosts = [rows[i] for i in rng.permutation(len(rows))[:100]]
    S = []
    for tic, tmag in hosts:
        for s in SEPS_PX:
            S.append(dict(tic=int(tic), tmag=tmag, sep_px=s, angle=float(rng.uniform(0, 2 * np.pi)),
                          period=float(rng.uniform(1, 10)), dur_h=float(rng.uniform(2, 5)), phase=float(rng.uniform(0, 1)), snr_target=15.0))
    doc = dict(test="C2-NEB-INJECT", decision="0077", created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               population=f"draw e: 100 hosts with 2-minute data, no known TOI, Tmag 8-13, not in earlier samples (of {len(rows)}; seed 20261235) x separations 0.5-3 px; P 1-10 d, T14 2-5 h, target-box SNR 15",
               criterion="0077 off_target share by separation; graded: lower 95% (Wilson) >= 70% for separations >= 1 px (21\")", sample=S)
    s = json.dumps(doc, indent=1, sort_keys=True); open(out, "w").write(s); _p.Path(out).chmod(0o444)
    print(len(S), "injections; sha256", hashlib.sha256(s.encode()).hexdigest())


def select(out):
    """100 hosts from the A5 host sample (quiet stars, no known signal), seed 20261231; one injection per separation bin per host."""
    H = _p.Path(__file__).resolve().parents[1] / "ops" / "calibration"
    a5 = json.load(open(H / "sample_a5.preregistered.json"))["sample"]
    rng = np.random.default_rng(20261231); hosts = [a5[i] for i in rng.permutation(len(a5))[:100]]
    S = []
    for h in hosts:
        for s in SEPS_PX:
            S.append(dict(tic=int(h["tic"]), tmag=h.get("tmag"), sep_px=s, angle=float(rng.uniform(0, 2 * np.pi)),
                          period=float(rng.uniform(1, 10)), dur_h=float(rng.uniform(2, 5)), phase=float(rng.uniform(0, 1)), snr_target=15.0))
    doc = dict(test="C2-NEB-INJECT", decision="0077", created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               population="100 hosts from sample_a5 (seed 20261231) x separations 0.5, 1, 1.5, 2, 3 px (10.5-63\"); P 1-10 d, T14 2-5 h, target-box SNR 15",
               criterion="0077 off_target share by separation; graded: lower 95% (Wilson) >= 70% for separations >= 1 px (21\")", sample=S)
    s = json.dumps(doc, indent=1, sort_keys=True); open(out, "w").write(s); _p.Path(out).chmod(0o444)
    print(len(S), "injections; sha256", hashlib.sha256(s.encode()).hexdigest())


SKY_FIXED = os.environ.get("NEB_SKY_FIXED", "1") == "1"     # amendment 8 default; draws a-e were run pixel-fixed


def inject(blob, P, t0, T14, sep, ang, snr_target):
    from astropy.io import fits
    from astropy.wcs import WCS
    h = fits.open(io.BytesIO(blob), memmap=False); d = h[1].data
    t = np.asarray(d["TIME"], float); F = np.array(d["FLUX"], float); q = np.asarray(d["QUALITY"], int)
    wc = WCS(h[2].header).celestial; ra0, de0 = float(h[0].header["RA_OBJ"]), float(h[0].header["DEC_OBJ"])
    wx, wy = map(float, wc.world_to_pixel_values(ra0, de0))
    ny, nx = F.shape[1:]; yy, xx = np.indices((ny, nx))
    if SKY_FIXED:
        # 0077 amendment 8: the neighbour is fixed on the sky (separation sep x 21", position angle ang from north through east), so
        # its pixel direction changes between sectors on different cameras, as a real neighbour's does. Draws a-e put it at a fixed
        # pixel direction in every sector, which favoured any rule that combines sectors in pixel coordinates.
        r_ = sep * 21 / 3600; ra_s = ra0 + r_ * np.sin(ang) / np.cos(np.radians(de0)); de_s = de0 + r_ * np.cos(ang)
        sx, sy = map(float, wc.world_to_pixel_values(ra_s, de_s))
    else:
        sx, sy = wx + sep * np.cos(ang), wy + sep * np.sin(ang)
    if not (0 <= sx < nx and 0 <= sy < ny): return None, "source outside the stamp"
    psf = np.exp(-((xx - sx) ** 2 + (yy - sy) ** 2) / (2 * PSF_SIG ** 2)); psf /= psf.sum()
    ok = np.isfinite(t) & (q == 0) & np.all(np.isfinite(F.reshape(len(F), -1)), axis=1)
    inn = ok & (np.abs((((t - t0) / P + 0.5) % 1 - 0.5) * P) < T14 / 2)
    if inn.sum() < 10: return None, "fewer than 10 in-eclipse cadences"
    px, py = int(round(wx)), int(round(wy)); box = (slice(max(py - 1, 0), py + 2), slice(max(px - 1, 0), px + 2))
    flux_box = F[ok][:, box[0], box[1]].sum(axis=(1, 2)); sig = 1.4826 * np.median(np.abs(np.diff(flux_box))) / np.sqrt(2)
    frac = psf[box].sum()
    if frac < 1e-4: return None, "source contributes nothing to the target box"
    A = snr_target * sig / np.sqrt(inn.sum()) / frac            # total deficit (e/s) at the source so the box sees SNR snr_target
    F[inn] -= A * psf
    h[1].data["FLUX"][:] = F.astype(h[1].data["FLUX"].dtype)
    b = io.BytesIO(); h.writeto(b); return b.getvalue(), dict(amp_es=float(A), box_frac=float(frac))


def run(sample, out, shard, nsh):
    from concurrent.futures import ThreadPoolExecutor
    from vic.config import ROOT
    from vic import fetch, campaign
    from vic.verify import diff_image, diff_verdict, diff_verdict_v2, diff_verdict_v3, aperture_verdict
    assert "/var/lib/vic" not in str(ROOT)
    S = json.load(open(sample))["sample"][int(shard)::int(nsh)]
    outp = _p.Path(out); done = {(r["tic"], r["sep_px"]) for r in map(json.loads, open(outp))} if outp.exists() else set()
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True); cache = {}
    with ThreadPoolExecutor(6) as pool:
        for x in S:
            if (x["tic"], x["sep_px"]) in done: continue
            rec = dict(x)
            try:
                if x["tic"] not in cache:
                    r = live.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (x["tic"],)).fetchone()
                    if not r: raise RuntimeError("host not in targets")
                    row = dict(zip(campaign.COLS, r)); fetch._SECTORS = None; fetch.plan(x["tic"], row["ra"], row["dec"], row["sectors"])
                    k = fetch._SECTORS; secs = [int(s) for s in str(row["sectors"]).split(",") if s.strip() and int(s) in k][:4]
                    us = [f"mast:TESS/product/tess{k[s]['ts']}-s{s:04d}-{x['tic']:016d}-{k[s]['scid']}-s_tp.fits" for s in secs]
                    cache.clear(); cache[x["tic"]] = [b for b in pool.map(fetch._get, us) if b is not None]
                blobs = cache[x["tic"]]
                if not blobs: raise RuntimeError("no target pixel file")
                t0 = None; di = []; notes = []
                for b in blobs:
                    from astropy.io import fits
                    with fits.open(io.BytesIO(b), memmap=False) as hh: tt = np.asarray(hh[1].data["TIME"], float)
                    if t0 is None: t0 = float(np.nanmin(tt)) + x["phase"] * x["period"]
                    nb, info = inject(b, x["period"], t0, x["dur_h"] / 24, x["sep_px"], x["angle"], x["snr_target"])
                    if nb is None: notes.append(info); continue
                    o = diff_image(nb, x["period"], t0, x["dur_h"] / 24)
                    if o: di.append(dict(dx_px=round(o["dx"], 3), dy_px=round(o["dy"], 3), diff_snr=round(o["snr"], 2), peak_on_target=o["peak_on_target"],
                                         snr_peak=round(o["snr_peak"], 2), peak_dist_px=round(o["peak_dist_px"], 2),
                                         dx_peak=round(o["dx_peak"], 3), dy_peak=round(o["dy_peak"], 3),
                                         dx_src=round(o["dx_src"], 3), dy_src=round(o["dy_src"], 3), snr_src=round(o["snr_src"], 2),
                                         dx_oot=round(o["dx_oot"], 3), dy_oot=round(o["dy_oot"], 3),
                                         ap_small=[round(float(x), 7) for x in o["ap_depths"][:, 0]], ap_large=[round(float(x), 7) for x in o["ap_depths"][:, 3]],
                                         cd=o.get("cd")))
                rec.update(sectors=di, notes=notes, v0077=diff_verdict(di, x.get("tmag")), v0077v2=diff_verdict_v2(di, x.get("tmag")), v0077v3=diff_verdict_v3(di, x.get("tmag")), ap0082=aperture_verdict(di))
            except Exception as e: rec["error"] = repr(e)[:200]
            with open(outp, "a") as f: f.write(json.dumps(rec, default=str) + "\n")


def report(out):
    import math, os
    K = os.environ.get("VKEY", "v0077"); HIT = os.environ.get("VHIT", "off_target")
    def wil(k, n, z=1.959964):
        if not n: return (float("nan"),) * 2
        p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); hh = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return (c - hh) / d, (c + hh) / d
    R = [json.loads(l) for l in open(out)]; ok = [r for r in R if "error" not in r and r.get("sectors")]
    print(f"injections {len(R)}; measured {len(ok)}; errors {sum('error' in r for r in R)}")
    for s in SEPS_PX:
        g = [r for r in ok if r["sep_px"] == s]; k = sum(r[K]["verdict"] == HIT for r in g)
        inc = sum(r[K]["verdict"] == "inconclusive" for r in g); lo, hi = wil(k, len(g))
        print(f"sep {s} px ({s * 21:.0f}\"): off_target {k}/{len(g)} = {100 * k / max(len(g), 1):.0f}% (95% {100 * lo:.0f}-{100 * hi:.0f}%); inconclusive {inc}")
    g = [r for r in ok if r["sep_px"] >= 1.0]; k = sum(r[K]["verdict"] == HIT for r in g); lo, _ = wil(k, len(g))
    print(f"graded (>= 1 px): {k}/{len(g)}, lower 95% {100 * lo:.1f}% -> {'PASS' if lo >= 0.70 else 'FAIL'} (>= 70%)")


if __name__ == "__main__":
    {"select": lambda: select(sys.argv[2]), "select_b": lambda: select_b(sys.argv[2]), "select_c": lambda: select_c(sys.argv[2]), "select_d": lambda: select_d(sys.argv[2]), "select_e": lambda: select_e(sys.argv[2]), "run": lambda: run(*sys.argv[2:6]), "report": lambda: report(sys.argv[2])}[sys.argv[1]]()
