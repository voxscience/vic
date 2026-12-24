"""Decision 0083 applied to trust test C3: the transit-level checks of tools/c3_check.py on every object of the population
(second detrending agreement, per-transit SNRs, SNR-grouped O-C), so the checks themselves are calibrated: how often they disagree
or call a timing variation on TFOP-confirmed planets, and on false positives. Uses the trial file cache. Never on the live root.
  VIC_ROOT=<trial root> python tools/c3_pop.py POP.json OUT.jsonl SHARD NSHARDS"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1])); _s.path.insert(0, str(_p.Path(__file__).resolve().parent))
import sys, os, json, time, sqlite3


def run(pop, out, shard, nsh):
    from concurrent.futures import ThreadPoolExecutor
    import numpy as np
    from wotan import flatten
    from vic.config import ROOT
    from vic.fetch import plan, download_star
    from vic.analyze import prepare
    from vic import campaign
    import c3_check as C
    assert "/var/lib/vic" not in str(ROOT)
    S = [x for x in json.load(open(pop))["sample"] if x["tic"] % int(nsh) == int(shard) and (not os.environ.get("C3_PART") or x["part"] == os.environ["C3_PART"])]
    S = [x for x in S if not os.environ.get("C3_LABELS") or x["label"] in os.environ["C3_LABELS"].split(",")]
    outp = _p.Path(out); done = {json.loads(l)["toi"] for l in open(outp)} if outp.exists() else set()
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    lcs = {}
    with ThreadPoolExecutor(6) as pool:
        for x in S:
            if x["toi"] in done: continue
            rec = dict(tic=x["tic"], toi=x["toi"], label=x["label"], disposition=x["disposition"], part=x["part"], period=x["period"], dur_h=x["dur_h"])
            t_ = time.time()
            try:
                r = live.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (x["tic"],)).fetchone()
                if not r: raise RuntimeError("not in targets (no stored sector list)")
                row = dict(zip(campaign.COLS, r))
                if not row.get("sectors"): raise RuntimeError("no 2-minute data")
                if x["tic"] not in lcs:
                    lcs.clear(); lcs[x["tic"]] = download_star(x["tic"], plan(x["tic"], row["ra"], row["dec"], row["sectors"]), pool)
                lc = lcs[x["tic"]]
                if lc is None: raise RuntimeError("no light curve")
                P, t0, D = x["period"], x["epoch_bjd"] - 2457000.0, x["dur_h"] / 24
                d = prepare(lc, row); w = 1 / d["sig"] ** 2
                d1, e1 = C.box(d["t"], d["r"], w, P, t0, D)
                t, f, e = C.bin10(lc); win = max(3 * D, 0.5)
                trend = flatten(t, f, method="biweight", window_length=win, edge_cutoff=0.0, break_tolerance=0.5, return_trend=True)[1]
                ok = np.isfinite(trend) & np.isfinite(f) & (trend > 0)
                d2, e2 = C.box(t[ok], f[ok] / trend[ok] - 1, (trend[ok] / e[ok]) ** 2, P, t0, D)
                rec.update(vic_depth_ppm=d1 * 1e6, vic_err_ppm=e1 * 1e6, wotan_depth_ppm=d2 * 1e6, wotan_err_ppm=e2 * 1e6,
                           agree_sigma=float(abs(d2 - d1) / np.hypot(e1, e2)))
                if os.environ.get("C3_NATIVE"):      # C3 v2 (0084): timing on the native 2-minute light curve (10-min bins blur ingress)
                    from vic.analyze import native as _native
                    nd = d.get("native") or _native(lc, d); d = dict(nd); w = 1 / d["sig"] ** 2
                tr = C.transit_times(d["t"], d["r"], w, P, t0, D)
                rec["n_transits"] = len(tr); rec["n_snr10"] = int(sum(z["snr_fixed"] >= 10 for z in tr))
                lab = C.snr_groups(d["t"], d["r"], w, P, t0, D); m = lab >= 0
                g = C.group_times(d["t"][m], d["r"][m], w[m], P, t0, D, lab[m]) if m.any() else []
                o = C.oc_test(g); rec["oc"] = {k: o.get(k) for k in ("testable", "n_used", "chi2", "dof", "p_constant_period", "max_abs_resid_sigma")}
            except Exception as ex: rec["error"] = repr(ex)[:200]
            rec["sec"] = round(time.time() - t_, 1)
            with open(outp, "a") as fh: fh.write(json.dumps(rec, default=float) + "\n")


if __name__ == "__main__":
    run(*sys.argv[2:6])
