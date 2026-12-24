"""Trust test D1 (decision 0092): injection completeness of the whole hunt (search + vetting + CANDIDATE rule), as Kepler
(Christiansen et al. 2016, 2020) and LEO-Vetter (Kunimoto et al. 2025 §6) measure it.
Hosts: ops/calibration/sample_d1.preregistered.json (hunt stars with no TOI). Per host: K planet copies (seed streams d1_1..K),
P log-uniform in [0.5, min(100, span/2)] d (redrawn until >= 2 transits fall in the data), b uniform [0, 0.9], depth set so the expected white-noise SNR is uniform in [4, 30]
(expected SNR = depth / sigma_10min * sqrt(points in transit)); plus one null copy (no injection; drawn ephemeris only) as the
control on chance matches. Each copy is searched by the unchanged production code (analyze; config + trial switches as set).
Recovered = truth.match at the injected period (within 1%, times aligned); aliases recorded separately.
  completeness.py run OUT.jsonl SHARD NSHARDS [K=3]  |  report OUT.jsonl"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys, json, time, sqlite3, numpy as np
from concurrent.futures import ThreadPoolExecutor
CAL = _p.Path(__file__).resolve().parents[1] / "ops" / "calibration"
COLS = ("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors")


def run(out, shard, nsh, K=3):
    from vic.config import ROOT
    if str(ROOT).rstrip("/") == "/var/lib/vic": sys.exit("refusing to run against the live data folder")
    from vic.fetch import plan, download_star
    from vic.analyze import prepare, analyze
    from vic import truth
    outp = _p.Path(out); done = {json.loads(l)["key"] for l in open(outp)} if outp.exists() else set()
    hosts = [x["tic"] for x in json.load(open(CAL / "sample_d1.preregistered.json"))["sample"]][int(shard)::int(nsh)]
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    def search(tic, lcx, lc, row):
        d = prepare(lcx, row); _, sx, _ = analyze(tic, d, lc["meta"], row, [], keep_work=False)
        return [dict(kind="periodic", period=s["period"], t0=s["t0"], dur_h=s["dur_h"], verdict=s["verdict"], flags=s["flags"],
                     snr_pink=s.get("snr_pink"), snr=s.get("snr"), sde=s.get("sde"), rank=s["rank"], depth_ppm=s.get("depth_ppm"),
                     demoted_by=s.get("demoted_by")) for s in sx if s["kind"] == "periodic"]
    with ThreadPoolExecutor(8) as pool:
        for tic in hosts:
            keys = [f"{tic}:d1_{j}" for j in range(1, int(K) + 1)] + [f"{tic}:null"]
            if all(k in done for k in keys): continue
            recs = []
            try:
                r = live.execute(f"SELECT {','.join(COLS)} FROM targets WHERE tic=?", (tic,)).fetchone()
                if r is None: raise RuntimeError("not in targets")
                row = dict(zip(COLS, r))
                lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
                if lc is None: raise RuntimeError("no 2-minute data")
                rad, teff = float(row["rad"] or 1.0), float(row["teff"] or 5500.0)
                sg = float(np.nanmedian(prepare(lc, row)["sig"]))
                for j in range(1, int(K) + 1):
                    key = f"{tic}:d1_{j}"
                    if key in done: continue
                    t_ = time.time(); rng = np.random.default_rng(abs(hash((tic, j, 20270105))) % (1 << 32))
                    for a in range(50):          # redraw until at least 2 transits fall in the data (multi-year gaps)
                        tag = f"d1_{j}" + (f"_{a}" if a else "")
                        _, p0 = truth.inject(lc, rad, teff, tic, p_range=(0.5, 100.0), rp_re=2.0, tag=tag)
                        if p0["n_in_data"] >= 2: break
                    snr_exp = float(rng.uniform(4, 30)); npts = max(p0["dur_h"] * 6 * max(p0["n_in_data"], 1), 1)
                    depth = snr_exp * sg / np.sqrt(npts)
                    lcx, prm = truth.inject(lc, rad, teff, tic, p_range=(0.5, 100.0), rp_re=float(np.sqrt(depth) * rad * 109.1), tag=tag)
                    sig = search(tic, lcx, lc, row); m = truth.match(prm, sig)
                    recs.append(dict(key=key, tic=tic, redraws=a, snr_exp=snr_exp, sigma_10min=sg, tmag=row["tmag"], truth={k: prm[k] for k in prm},
                                     **m, n_signals=len(sig), signals=sig[:5], sec=round(time.time() - t_, 1)))
                if f"{tic}:null" not in done:
                    for a in range(50):
                        _, p0 = truth.inject(lc, rad, teff, tic, p_range=(0.5, 100.0), rp_re=2.0, tag="d1_1" + (f"_{a}" if a else ""))
                        if p0["n_in_data"] >= 2: break
                    sig = search(tic, lc, lc, row); m = truth.match(p0, sig)
                    recs.append(dict(key=f"{tic}:null", tic=tic, truth={k: p0[k] for k in p0}, **m, n_signals=len(sig), signals=sig[:5]))
            except Exception as e:
                recs += [dict(key=k, tic=tic, error=repr(e)[:200]) for k in keys if k not in done and k not in {x["key"] for x in recs}]
            with open(outp, "a") as f:
                for x in recs: f.write(json.dumps(x, default=float) + "\n")


def report(out):
    from scipy.stats import beta
    lo = lambda k, n: beta.ppf(0.05, k, n - k + 1) if k else 0.0
    up = lambda k, n: beta.ppf(0.95, k + 1, n - k) if k < n else 1.0
    R = [json.loads(l) for l in open(out)]; P = [r for r in R if ":d1_" in r["key"] and "error" not in r]
    N = [r for r in R if r["key"].endswith(":null") and "error" not in r]
    print(f"copies {len(R)}; planet copies searched {len(P)}; null copies {len(N)}; errors {sum('error' in r for r in R)}")
    cand = lambda r: r.get("recovered") and r.get("recovered_as") == "period" and r.get("rec_verdict") == "CANDIDATE"
    for lo_s, hi_s in ((4, 7), (7, 10), (10, 12), (12, 15), (15, 20), (20, 30)):
        g = [r for r in P if lo_s <= r["snr_exp"] < hi_s]
        if g: print(f"  SNR_exp {lo_s:>2}-{hi_s:<2}: found {sum(bool(r.get('recovered')) for r in g)/len(g):6.1%}  CANDIDATE {sum(map(cand, g))/len(g):6.1%}  (n={len(g)})")
    g = [r for r in P if r["snr_exp"] >= 12 and r["truth"].get("n_in_data", 0) >= 5]; k = sum(map(cand, g)); n = len(g)
    if n:
        v = "PASS" if lo(k, n) >= 0.90 else "FAIL" if up(k, n) < 0.90 else "UNRESOLVED"
        print(f"D1 mark (SNR_exp >= 12, >= 5 transits): CANDIDATE {k}/{n} = {k/n:.1%} (95% one-sided {lo(k,n):.1%}..{up(k,n):.1%}) -> {v} (mark: lower >= 90%, target 95%)")
    c = sum(bool(r.get("recovered")) for r in N); print(f"control (null copies matched at the drawn period): {c}/{len(N)}")


if __name__ == "__main__":
    {"run": lambda: run(*sys.argv[2:6]), "report": lambda: report(sys.argv[2])}[sys.argv[1]]()
