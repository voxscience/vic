"""Targeted injection study for decision 0006: does adaptive biweight detrending recover more long-duration
transits than the v1 1-day running median, on real TESS light curves?

Same star, same injected planet, two detrendings, same search and vetting. Stars: TOI hosts from the
2026-12-13 benchmark with at least 300 d of coverage (deterministic: lowest TIC IDs first). Injections use the
production code (truth.inject) with in-process settings: P log-uniform 20-100 d, Rp log-uniform 1.5-3.5 Re,
own seed. Known objects stay masked by analyze() as in production.
Development run: nothing is written to the database; results go to state/long_transit_study.(ecsv|json).
  python tools/long_transit_study.py [n_stars]"""
import sys, json, pathlib, time, numpy as np
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from vic.config import STATE, TRUTH, PMAX_D
from vic.db import connect
from vic.fetch import plan, download_star
from vic.analyze import analyze, stellar
from vic.prep import binlc, detrend, adaptive_window, choose_window
from vic.known import load as load_known
from vic.formats import ecsv
from vic import truth

N = int(sys.argv[1]) if len(sys.argv) > 1 else 60
TRUTH.update(p_min_d=20.0, p_max_d=100.0, rp_min_re=1.5, rp_max_re=3.5, seed=20261214)   # this process only
c = connect(); known = load_known()
bench = sorted({json.loads(l)["tic"] for l in open(STATE / "benchmark.jsonl")})
rows, t0 = [], time.time()
with ThreadPoolExecutor(12) as pool:
    for tic in bench:
        if len(rows) >= N: break
        r = c.execute("SELECT tic,priority,nsec,tmag,teff,rad,known_toi,ra,dec,sectors FROM targets WHERE tic=?", (tic,)).fetchone()
        if not r: continue
        row = dict(zip(("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors"), r))
        try:
            lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
            if lc is None or float(lc["t"].max() - lc["t"].min()) < 300: continue
            rad, rho, teff = stellar(lc["meta"], row)
            lci, p = truth.inject(lc, rad, teff, tic)
            if p["n_in_data"] < 3: continue
            b = binlc(lci); kn = known.get(tic, [])
            cap = adaptive_window(rho, float(b["t"].max() - b["t"].min()), PMAX_D); w, mads = choose_window(b, cap)
            out = dict(tic=tic, period=p["period"], rp_re=p["rp_re"], dur_h=p["dur_h"], depth_ppm=p["depth_ppm"],
                       n_transits=p["n_in_data"], window_cap_d=cap, window_d=w)
            for name, d in (("median", detrend(b)), ("biweight", detrend(b, "biweight", w))):
                if len(d["t"]) < 500: continue
                # Signal kept at the TRUE ephemeris (no search): depth retained and transit SNR, the direct
                # measure of what the filter does, independent of search thresholds.
                ph = ((d["t"] - (p["t0"] - 2457000)) / p["period"] + 0.5) % 1 - 0.5
                intr = np.abs(ph * p["period"] * 24) < 0.35 * p["dur_h"]
                oot = np.abs(ph * p["period"] * 24) > 1.5 * p["dur_h"]
                if intr.sum() > 3:
                    dep = -np.mean(d["r"][intr]) + np.mean(d["r"][oot])
                    noise = 1.4826 * np.median(np.abs(d["r"][oot] - np.median(d["r"][oot])))
                    out[f"{name}_depth_kept"] = float(dep / (p["depth_ppm"] / 1e6))
                    out[f"{name}_true_snr"] = float(dep / noise * np.sqrt(intr.sum()))
                _, sx, _ = analyze(tic, d, lc["meta"], row, kn)
                m = truth.match(p, sx)
                out[f"{name}_found"] = int(m["recovered"])
                out[f"{name}_candidate"] = int(m["recovered"] and m["rec_verdict"] == "CANDIDATE")
                out[f"{name}_snr"] = m["rec_snr"]
            rows.append(out)
            print(len(rows), tic, f"P={p['period']:.1f} dur={p['dur_h']:.1f}h w={w}",
                  "median", out.get("median_candidate"), "biweight", out.get("biweight_candidate"), flush=True)
        except Exception as e:
            print("skip", tic, repr(e)[:120], flush=True)

ecsv(STATE / "long_transit_study.ecsv", rows, meta=dict(seed=20261214, note="decision 0006 targeted injections"))
def rate(k, sel=lambda r: True):
    s = [r for r in rows if sel(r) and k in r]; return (sum(r[k] for r in s), len(s))
summary = {}
for lab, sel in (("all", lambda r: True), ("dur_lt_8h", lambda r: r["dur_h"] < 8), ("dur_ge_8h", lambda r: r["dur_h"] >= 8)):
    summary[lab] = {k: rate(k, sel) for k in ("median_candidate", "biweight_candidate", "median_found", "biweight_found")}
both = [r for r in rows if "median_candidate" in r and "biweight_candidate" in r]
summary["paired"] = dict(only_biweight=sum(r["biweight_candidate"] and not r["median_candidate"] for r in both),
                         only_median=sum(r["median_candidate"] and not r["biweight_candidate"] for r in both),
                         n=len(both), minutes=round((time.time() - t0) / 60, 1))
for lab, sel in (("all", lambda r: True), ("dur_lt_8h", lambda r: r["dur_h"] < 8), ("dur_ge_8h", lambda r: r["dur_h"] >= 8)):
    s = [r for r in rows if sel(r) and "median_true_snr" in r and "biweight_true_snr" in r]
    if s:
        ratio = np.array([r["biweight_true_snr"] / r["median_true_snr"] for r in s if r["median_true_snr"] > 0])
        summary[lab]["true_snr_ratio_biweight_over_median"] = dict(median=float(np.median(ratio)),
            q25=float(np.percentile(ratio, 25)), q75=float(np.percentile(ratio, 75)), n=len(ratio))
        summary[lab]["depth_kept_median"] = float(np.median([r["median_depth_kept"] for r in s]))
        summary[lab]["depth_kept_biweight"] = float(np.median([r["biweight_depth_kept"] for r in s]))
(STATE / "long_transit_study.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
