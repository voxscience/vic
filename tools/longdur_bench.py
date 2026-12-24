"""Long-duration transit test for decision 0070 (pass mark 4, added 2026-12-23 after a unit test showed a 0.5-d biweight erasing
a 9-h transit). Hippke et al. 2019 (AJ 158, 143, sec. 4): a sliding window should be about 3 x the transit duration to keep the
depth; Vic's window chooser may go as short as 0.5 d on variable stars, so long transits are the case at risk.

One injected transit train per host of the frozen flow sample (decision 0063 hosts, already vetted as quiet), drawn with its own
seed stream ("longdur"): P 8-25 d, b <= 0.3, planet radius set so the expected box SNR is 20 (from the host's own 10-min noise,
switch off). Each copy is searched with detrend_biweight_adaptive off and on; recovered = a CANDIDATE at the injected period (or
1/2, 2x alias, truth.match). Reported for all copies and for T14 >= 6 h. Pass: recovery on not lower than off (one-sided exact
McNemar p >= 0.05 for a decrease), for all and for T14 >= 6 h.

  python tools/longdur_bench.py run SHARD NSHARDS     appends state/longdur/longdur_SHARD.jsonl (resumable)
  python tools/longdur_bench.py report"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys, os, json, sqlite3, time, pathlib
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from vic.config import ROOT as DATA, SWITCHES

REPO = pathlib.Path(__file__).resolve().parents[1]
SAMPLE = REPO / "ops" / "calibration" / "sample_flow.preregistered.json"; OUT = DATA / "state" / "longdur"
LIVE_DB = "/var/lib/vic/state/vic.db"; TARGET_SNR = 20.0


def run(shard, nsh):
    if str(DATA).rstrip("/") == "/var/lib/vic": sys.exit("refusing to run against the live data folder")
    from vic.fetch import plan, download_star
    from vic.analyze import prepare, analyze
    from vic import truth
    OUT.mkdir(parents=True, exist_ok=True); outp = OUT / f"longdur_{shard}.jsonl"
    done = {json.loads(l)["tic"] for l in open(outp)} if outp.exists() else set()
    hosts = json.load(open(SAMPLE))["sample"][shard::nsh]; live = sqlite3.connect(f"file:{LIVE_DB}?mode=ro", uri=True)
    cols = ("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors")
    with ThreadPoolExecutor(8) as pool:
        for h in hosts:
            if h["tic"] in done: continue
            rec = dict(tic=h["tic"])
            try:
                row = dict(zip(cols, live.execute(f"SELECT {','.join(cols)} FROM targets WHERE tic=?", (h["tic"],)).fetchone()))
                lc = download_star(h["tic"], plan(h["tic"], row["ra"], row["dec"], row["sectors"]), pool)
                if lc is None: raise RuntimeError("no light curve")
                rad = float(row["rad"] or 1.0); teff = float(row["teff"] or 5500)
                SWITCHES[os.environ.get("LD_SWITCH", "detrend_biweight_adaptive")] = False
                sig = float(np.nanmedian(prepare(lc, row)["sig"]))
                _, p0 = truth.inject(lc, rad, teff, h["tic"], p_range=(8, 25), rp_re=2.0, b_max=0.3, tag="longdur")
                nbin = max(p0["dur_h"] * 6 * max(p0["n_in_data"], 1), 1)
                depth = TARGET_SNR * sig / np.sqrt(nbin); rp_re = float(np.sqrt(depth) * rad * 109.1)
                lcx, prm = truth.inject(lc, rad, teff, h["tic"], p_range=(8, 25), rp_re=rp_re, b_max=0.3, tag="longdur")
                rec.update(period=prm["period"], dur_h=prm["dur_h"], depth_ppm=prm["depth_ppm"], n_tr=prm["n_in_data"], rp_re=rp_re, sig_ppm=sig * 1e6)
                for arm, on in (("off", False), ("on", True)):
                    SWITCHES[os.environ.get("LD_SWITCH", "detrend_biweight_adaptive")] = on
                    d = prepare(lcx, row); _, sx, _ = analyze(h["tic"], d, lc["meta"], row, [])
                    m = truth.match(prm, sx)
                    rec[arm] = dict(found=m["recovered"], verdict=m["rec_verdict"], snr=m["rec_snr"], flags=m["rec_flags"],
                                    window=list(d.get("detrend", ())) if isinstance(d.get("detrend"), tuple) else None)
            except Exception as e:
                rec["error"] = repr(e)[:200]
            finally:
                SWITCHES[os.environ.get("LD_SWITCH", "detrend_biweight_adaptive")] = False
            with open(outp, "a") as f: f.write(json.dumps(rec, default=float) + "\n")


def report():
    from scipy.stats import binomtest
    R = [json.loads(l) for f in sorted(OUT.glob("longdur_*.jsonl")) for l in open(f)]
    G = [r for r in R if "error" not in r and "on" in r]
    L = ["# 0070 pass mark 4: long-duration injections, detrend_biweight_adaptive off vs on", "",
         f"Hosts: {len(R)}; errors: {len(R) - len(G)}", "", "| Subset | n | CANDIDATE off | CANDIDATE on | on only | off only | one-sided p (decrease) | Verdict |", "|---|---|---|---|---|---|---|---|"]
    for lab, sel in (("all", lambda r: True), ("T14 >= 6 h", lambda r: r["dur_h"] >= 6)):
        g = [r for r in G if sel(r)]
        c = lambda r, a: r[a]["found"] and r[a]["verdict"] == "CANDIDATE"
        off = sum(c(r, "off") for r in g); on = sum(c(r, "on") for r in g)
        b = sum(c(r, "on") and not c(r, "off") for r in g); d = sum(c(r, "off") and not c(r, "on") for r in g)
        p = binomtest(d, b + d, 0.5, alternative="greater").pvalue if b + d else 1.0
        L.append(f"| {lab} | {len(g)} | {off} | {on} | {b} | {d} | {p:.3f} | {'PASS' if p >= 0.05 else 'FAIL'} |")
    fl = lambda a: sum("centroid" in (r[a].get("flags") or "") for r in G)
    L += ["", f"Centroid flag on these flux-only injections: off {fl('off')}, on {fl('on')} of {len(G)}"]
    out = "\n".join(L); print(out); (OUT / "LONGDUR_REPORT.md").write_text(out + "\n")


if __name__ == "__main__":
    run(int(sys.argv[2]), int(sys.argv[3])) if sys.argv[1] == "run" else report()
