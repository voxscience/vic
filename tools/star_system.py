"""Several signals on one star: LEO-Vetter on each, a joint fit, alias tests, full-frame difference images, and optionally a second
full review (fit, verify, TRICERATOPS) of chosen signals. Run it on a trial data root; it publishes nothing.

  VIC_ROOT=<trial root> python tools/star_system.py TIC Rstar Mstar Teff [--review SID ...]

Writes state/system/TIC<tic>.json."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import json, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
from vic import analyze as A, deep, ffi_diff as F, leo, review, vet
from vic.bls_gpu import search, sde
from vic.config import ROOT, STATE, PMIN_D, PMAX_D, OVERSAMPLE
from vic.db import connect, now
from vic.fetch import plan, download_star
from vic.known import load

def peak(d, rho):
    w = 1 / d["sig"] ** 2; y = d["r"] - np.average(d["r"], weights=w); o = search(d["t"], y, w, rho, PMIN_D, PMAX_D, OVERSAMPLE); s, z = sde(o["power"]); i = int(np.argmax(s))
    return dict(period=float(1 / o["freq"][i]), snr=float(s[i]), sde=float(z[i]))

def main():
    tic = int(sys.argv[1]); R, M, T = (float(x) for x in sys.argv[2:5]); sids = [int(x) for x in sys.argv[sys.argv.index("--review") + 1:]] if "--review" in sys.argv else []
    if str(ROOT) == "/var/lib/vic": sys.exit("use a trial data root, not the live one")
    c = connect(); rho = M / R ** 3; out = dict(tic=tic, utc=now(), star=dict(rad=R, mass=M, teff=T)); pool = ThreadPoolExecutor(8); known = load()
    ra, dec, secs, tmag = c.execute("SELECT ra, dec, sectors, tmag FROM targets WHERE tic=?", (tic,)).fetchone()
    S = [dict(zip(("sid", "P", "t0", "dur", "dep"), x)) for x in c.execute("SELECT id, period, t0-2457000, dur_h/24, depth_ppm FROM signals WHERE tic=? AND kind='periodic' ORDER BY rank", (tic,))]
    lc = download_star(tic, plan(tic, ra, dec, secs), pool); d = A.prepare(lc); out["sectors"] = sorted(int(s) for s in np.unique(lc["sector"]))
    hide = lambda d, skip: [d := vet.mask(d, x["P"], x["t0"], x["dur"]) for x in S if x is not skip][-1] if len(S) > 1 else d
    star = dict(leo.star_dict(R, T), mass=M, e_mass=0.1 * M, rho=rho); out["signals"] = []
    for s in S:
        d1 = hide(d, s); p, e, red, ok = review.fit_transit(d1["t"], d1["r"], d1["sig"], s["P"], s["t0"], s["dur"], s["dep"] / 1e6); s["fit"] = p; r = dict(signal_id=s["sid"], period=p[0], period_err=e[0], t0_btjd=p[1], depth_ppm=p[2] * 1e6, depth_err_ppm=e[2] * 1e6, duration_h=p[3] * 24, rp_re=float(np.sqrt(p[2]) * R * 109.1))
        r["found_again_with_others_masked"] = peak(d1, rho)
        for name, dd in (("others_masked", d1), ("nothing_masked", d)):
            try: m, fa, fp, why = leo.compute(tic, 1, dd["t"], dd["r"], dd["sig"], p[0], p[1], p[3], star); r["leo_" + name] = dict(false_alarm=fa, false_positive=fp, failed=why, metrics=m)
            except Exception as ex: r["leo_" + name] = dict(error=repr(ex)[:200])
        ep = np.round((d["t"] - p[1]) / p[0]).astype(int); tr = [k for k in np.unique(ep) if (np.abs(d["t"] - p[1] - k * p[0]) < p[3] / 2).sum() >= 10]
        near = lambda t, o: abs((t - o["fit"][1]) / o["fit"][0] - round((t - o["fit"][1]) / o["fit"][0])) * o["fit"][0] < (p[3] + o["fit"][3]) / 2
        s["tr"] = [p[1] + k * p[0] for k in tr]; s["near"] = near; out["signals"].append(r)
        o = [(x["P"], x["t0"], x["dur"]) for x in S if x is not s]; f = F.run(tic, ra, dec, p[0], p[1], p[3], o, expect=F.expected_flux(p[2], tmag))
        r["full_frame_image"] = dict(verdict=f["verdict"], sectors=[{k: x.get(k) for k in ("sector", "offset_arcsec", "quality", "fit_snr", "core_sig", "n_transits")} for x in f["sectors"]])
    for s, r in zip(S, out["signals"]): r["transits"] = len(s["tr"]); r["transits_overlapping_another_signal"] = sum(any(s["near"](t, o) for o in S if o is not s) for t in s["tr"])
    # joint fit: the depths of all signals at once, every data point used
    X = np.stack([np.ones_like(d["t"])] + [review.model(d["t"], np.r_[s["fit"][:2], 1.0, s["fit"][3:]]) for s in S], 1) / d["sig"][:, None]; y = d["r"] / d["sig"]
    b, *_ = np.linalg.lstsq(X, y, rcond=None); C = np.linalg.inv(X.T @ X); red = float(np.sum((y - X @ b) ** 2) / len(y)); cor = C / np.sqrt(np.outer(np.diag(C), np.diag(C)))
    out["joint"] = dict(depth_ppm=[float(abs(v) * 1e6) for v in b[1:]], err_ppm=[float(np.sqrt(C[i, i] * max(red, 1)) * 1e6) for i in range(1, len(b))], sign=[float(np.sign(v)) for v in b[1:]], red_chi2=red,
                        correlation=[[round(float(cor[i, j]), 3) for j in range(1, len(b))] for i in range(1, len(b))])
    out["joint"]["delta_chi2_without"] = []
    for i in range(1, len(b)):
        k = [j for j in range(len(b)) if j != i]; b2, *_ = np.linalg.lstsq(X[:, k], y, rcond=None); out["joint"]["delta_chi2_without"].append(float(np.sum((y - X[:, k] @ b2) ** 2) - np.sum((y - X @ b) ** 2)))
    P = [s["fit"][0] for s in S]; out["nearest_ratios"] = {}
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            q = max(P[i], P[j]) / min(P[i], P[j]); best = min(((abs(q * n / m - 1), f"{m}:{n}") for n in range(1, 6) for m in range(n, 16) if np.gcd(n, m) == 1)); out["nearest_ratios"][f"{P[i]:.3f}/{P[j]:.3f}"] = dict(ratio=float(q), nearest=best[1], off_percent=round(best[0] * 100, 2))
    al = d
    for s in S: al = vet.mask(al, s["P"], s["t0"], s["dur"])
    out["strongest_left_over"] = peak(al, rho); inv = dict(al, r=-al["r"]); out["strongest_inverted_all_masked"] = peak(inv, rho)
    for sid in sids:
        row = c.execute("SELECT id, tic, period, t0, dur_h, depth_ppm, snr FROM signals WHERE id=?", (sid,)).fetchone(); cols = [x[1] for x in c.execute("PRAGMA table_info(signals)")]
        st, score, why, fit, dd = review.review_signal(c, row, pool, known); path = review.package(tic, sid, row, fit, why, dd, dict(zip(cols, c.execute("SELECT * FROM signals WHERE id=?", (sid,)).fetchone())))
        fs, info = deep.run_one(c, sid, tic, json.dumps(fit, default=float), str(path), known); out.setdefault("review", {})[sid] = dict(first=st, reasons=why, final=fs, deep=info, rho_max_ratio=fit["rho_max_ratio"], sector_p=fit["sector_consistency_p"], depth_snr=fit["depth_snr"])
    o = STATE / "system"; o.mkdir(exist_ok=True); (o / f"TIC{tic}.json").write_text(json.dumps(out, indent=1, default=float))
    slim = json.loads(json.dumps(out, default=float)); [x[k].pop("metrics", None) for x in slim["signals"] for k in ("leo_others_masked", "leo_nothing_masked")]; print(json.dumps(slim, indent=None))

if __name__ == "__main__":
    main()
