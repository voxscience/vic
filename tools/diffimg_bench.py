"""Decision 0077 measurement (trust test C2): per-transit difference images and the 0077 verdict at the catalogue ephemeris for a
pre-registered sample (planets: off-target calls; nearby eclipsing binaries: catch rate). Also records the old rule (offset > 3 sigma
without floor) on the same images. Writes one JSON line per object; resumable; shardable.
Usage: diffimg_bench.py run <sample.json> <out.jsonl> <shard> <nshards> | report <out.jsonl>"""
import sys, os, json, sqlite3, pathlib as _p, numpy as np
sys.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from flag_bench import retry                                    # noqa: E402  (same MAST retry helper)


def run(sample, out, shard, nsh):
    from concurrent.futures import ThreadPoolExecutor
    from vic.config import ROOT
    from vic import fetch, campaign
    from vic.verify import diff_image, diff_verdict, diff_verdict_v2, diff_verdict_v3, aperture_verdict
    assert "/var/lib/vic" not in str(ROOT)
    S = json.load(open(sample))["sample"][int(shard)::int(nsh)]
    if os.environ.get("DI_LABELS"): S = [x for x in S if x["label"] in os.environ["DI_LABELS"].split(",")]
    outp = _p.Path(out); done = {json.loads(l)["tic"] for l in open(outp)} if outp.exists() else set()
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    fl = lambda v: None if v is None or str(v) in ("--", "nan") else float(v)
    with ThreadPoolExecutor(6) as pool:
        for x in S:
            if x["tic"] in done: continue
            rec = dict(tic=x["tic"], toi=x["toi"], label=x["label"], tmag=x.get("tmag"), source_tic=x.get("source_tic"))
            try:
                r = live.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (x["tic"],)).fetchone()
                if r: row = dict(zip(campaign.COLS, r))
                else:
                    from astroquery.mast import Catalogs, Observations
                    m = retry(lambda: Catalogs.query_criteria(catalog="Tic", ID=[str(x["tic"])]), x["tic"])
                    o = retry(lambda: Observations.query_criteria(obs_collection="TESS", target_name=str(x["tic"]), dataproduct_type="timeseries",
                                                                  t_exptime=[119, 121]), x["tic"])
                    if m is None or o is None or not len(m): raise RuntimeError("MAST failed")
                    secs = sorted({int(v) for v in o["sequence_number"]}) if len(o) else []
                    row = dict(ra=float(m[0]["ra"]), dec=float(m[0]["dec"]), sectors=",".join(map(str, secs)))
                if not row.get("sectors"): raise RuntimeError("no 2-minute data")
                fetch._SECTORS = None; fetch.plan(x["tic"], row["ra"], row["dec"], row["sectors"]); k = fetch._SECTORS
                secs = [int(s) for s in str(row["sectors"]).split(",") if s.strip() and int(s) in k][:int(os.environ.get("DI_MAXSEC", 14))]
                us = [(s, f"mast:TESS/product/tess{k[s]['ts']}-s{s:04d}-{x['tic']:016d}-{k[s]['scid']}-s_tp.fits") for s in secs]
                bl = list(pool.map(lambda u: (u[0], fetch._get(u[1])), us))
                P, t0, D = x["period"], x["epoch_bjd"] - 2457000.0, x["dur_h"] / 24
                di = []
                for s, b in bl:
                    if b is None: continue
                    o = diff_image(b, P, t0, D)
                    if o: di.append(dict(sector=s, dx_px=round(o["dx"], 3), dy_px=round(o["dy"], 3), diff_snr=round(o["snr"], 2),
                                         peak_on_target=o["peak_on_target"], n_transits=o["n_transits"],
                                         snr_peak=round(o["snr_peak"], 2), peak_dist_px=round(o["peak_dist_px"], 2),
                                         dx_peak=round(o["dx_peak"], 3), dy_peak=round(o["dy_peak"], 3),
                                         dx_src=round(o["dx_src"], 3), dy_src=round(o["dy_src"], 3), snr_src=round(o["snr_src"], 2),
                                         dx_oot=round(o["dx_oot"], 3), dy_oot=round(o["dy_oot"], 3),
                                         ap_small=[round(float(x), 7) for x in o["ap_depths"][:, 0]], ap_large=[round(float(x), 7) for x in o["ap_depths"][:, 3]],
                                         cd=o.get("cd")))
                rec["sectors"] = di; rec["v0077"] = diff_verdict(di, fl(x.get("tmag"))); rec["v0077v2"] = diff_verdict_v2(di, fl(x.get("tmag"))); rec["v0077v3"] = diff_verdict_v3(di, fl(x.get("tmag"))); rec["ap0082"] = aperture_verdict(di)
                use = [d for d in di if d["diff_snr"] >= 3]                 # old rule (verify.py before 0077), same images
                if use:
                    w = np.array([d["diff_snr"] ** 2 for d in use]); mx = np.average([d["dx_px"] for d in use], weights=w)
                    my = np.average([d["dy_px"] for d in use], weights=w); rec["old_sigma"] = round(float(np.hypot(mx, my) * np.sqrt(w.sum())), 2)
            except Exception as e: rec["error"] = repr(e)[:200]
            with open(outp, "a") as f: f.write(json.dumps(rec, default=str) + "\n")


def report(out):
    import os
    from scipy.stats import beta
    K = os.environ.get("VKEY", "v0077"); HIT = os.environ.get("VHIT", "off_target")
    R = [json.loads(l) for l in open(out)]; ok = [r for r in R if "error" not in r]
    ub = lambda k, n: beta.ppf(0.95, k + 1, n - k) if n else float("nan")
    for lab in ("planet", "neb"):
        g = [r for r in ok if r["label"] == lab]; c = {}
        for r in g: c[r[K]["verdict"]] = c.get(r[K]["verdict"], 0) + 1
        old = sum((r.get("old_sigma") or 0) > 3 for r in g)
        print(f"{lab}: measured {len(g)} of {sum(r['label'] == lab for r in R)}; 0077 verdicts {c}; old rule (> 3 sigma, no floor) {old}")
        if lab == "planet":
            k = c.get(HIT, 0); print(f"  {HIT} calls on planets {k}/{len(g)}, one-sided 95% upper {100 * ub(k, len(g)):.1f}% (pass <= 5%)")


if __name__ == "__main__":
    {"run": lambda: run(*sys.argv[2:6]), "report": lambda: report(sys.argv[2])}[sys.argv[1]]()
