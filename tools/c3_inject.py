"""Trust test C3 held-out grade (decision 0084, amendment 1): the transit-level checks of tools/c3_check.py on injected planets.
Data: the D1 injection copies (tools/completeness.py, pre-registered hosts ops/calibration/sample_d1.preregistered.json, seed
stream 20270105) that the unchanged search recovered at the injected period with verdict CANDIDATE, i.e. the signals that would
get a vetting sheet. None of them was seen when 0084's floor (0.15) and O-C scale were chosen (development used TFOP CP/KP).
Each copy's light curve is rebuilt exactly (truth.inject with the same tag and radius; the drawn period is checked against the
stored truth) and the checks run at the RECOVERED ephemeris, as on a sheet. Injected planets have no timing variations, so the
O-C test's false-variation rate is measured without the real-TTV confusion of confirmed multi-planet systems.
  VIC_ROOT=<trial root> python tools/c3_inject.py run D1.jsonl OUT.jsonl SHARD NSHARDS  |  report OUT.jsonl"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1])); _s.path.insert(0, str(_p.Path(__file__).resolve().parent))
import sys, json, sqlite3, numpy as np
from concurrent.futures import ThreadPoolExecutor

FLOOR = 0.15          # decision 0084: detrender systematic, 15% of the depth (fixed on development CP/KP)
OC_SCALE = 3.0        # decision 0084 development: best scale tried (still above the bound there); fixed before this run
PFX = __import__("os").environ.get("D1_PREFIX", "d1_")   # 0084 am. 3: "c3x_" for the dedicated O-C draw
COLS = ("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors")


def select(d1):
    """The pre-registered selection: recovered at the injected period with verdict CANDIDATE, all of them, in key order."""
    R = [json.loads(l) for l in open(d1)]
    R = [r for r in R if r.get("recovered") == 1 and r.get("recovered_as") == "period" and r.get("rec_verdict") == "CANDIDATE" and f":{PFX}" in r["key"]]
    return sorted(R, key=lambda r: r["key"])


def run(d1, out, shard, nsh):
    from wotan import flatten
    from vic.config import ROOT
    from vic.fetch import plan, download_star
    from vic.analyze import prepare
    from vic import truth
    import c3_check as C
    if str(ROOT).rstrip("/") == "/var/lib/vic": sys.exit("refusing to run against the live data folder")
    outp = _p.Path(out); done = {json.loads(l)["key"] for l in open(outp)} if outp.exists() else set()
    S = [r for r in select(d1) if r["tic"] % int(nsh) == int(shard) and r["key"] not in done]
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    with ThreadPoolExecutor(6) as pool:
        for r in S:
            rec = dict(key=r["key"], tic=r["tic"], snr_exp=r.get("snr_exp"), rec_snr=r.get("rec_snr"))
            try:
                row = dict(zip(COLS, live.execute(f"SELECT {','.join(COLS)} FROM targets WHERE tic=?", (r["tic"],)).fetchone()))
                lc = download_star(r["tic"], plan(r["tic"], row["ra"], row["dec"], row["sectors"]), pool)
                rad, teff = float(row["rad"] or 1.0), float(row["teff"] or 5500.0)
                j = r["key"].split(f":{PFX}")[1]; tag = f"{PFX}{j}" + (f"_{r['redraws']}" if r.get("redraws") else "")
                lcx, prm = truth.inject(lc, rad, teff, r["tic"], p_range=(0.5, 100.0), rp_re=r["truth"]["rp_re"], tag=tag)
                if abs(prm["period"] / r["truth"]["period"] - 1) > 1e-9: raise RuntimeError("injection not reproduced (period differs)")
                sg = [s for s in r["signals"] if abs(s["period"] / r["rec_period"] - 1) < 1e-9][0]
                P, D = sg["period"], sg["dur_h"] / 24; t0 = sg["t0"] - 2457000.0 if sg["t0"] > 2400000 else sg["t0"]
                d = prepare(lcx, row); w = 1 / d["sig"] ** 2
                d1_, e1 = C.box(d["t"], d["r"], w, P, t0, D)
                t, f, e = C.bin10(lcx); win = max(3 * D, 0.5)
                trend = flatten(t, f, method="biweight", window_length=win, edge_cutoff=0.0, break_tolerance=0.5, return_trend=True)[1]
                ok = np.isfinite(trend) & np.isfinite(f) & (trend > 0)
                d2, e2 = C.box(t[ok], f[ok] / trend[ok] - 1, 1 / (e[ok] / trend[ok]) ** 2, P, t0, D)
                agree = abs(d2 - d1_) / np.sqrt(e1 ** 2 + e2 ** 2 + (FLOOR * max(d1_, 0)) ** 2)
                lab = C.snr_groups(d["t"], d["r"], w, P, t0, D); m = lab >= 0
                trs = C.group_times(d["t"][m], d["r"][m], w[m], P, t0, D, lab[m])
                oc = C.oc_test(trs)
                rec.update(P=P, dur_h=sg["dur_h"], vic_depth_ppm=d1_ * 1e6, vic_err_ppm=e1 * 1e6, wotan_depth_ppm=d2 * 1e6, wotan_err_ppm=e2 * 1e6,
                           wotan_snr=d2 / e2, agree_sigma=float(agree), detrend_passes=bool(agree < 3 and d2 / e2 >= 7),
                           injected_depth_ppm=r["truth"]["depth_ppm"], oc={k: oc.get(k) for k in ("testable", "n_used", "chi2", "dof", "p_constant_period")},
                           oc_times=[{k: x.get(k) for k in ("epoch", "oc_min", "oc_err_min", "snr_fixed")} for x in trs])
            except Exception as ex:
                rec["error"] = repr(ex)[:200]
            with open(outp, "a") as fh: fh.write(json.dumps(rec, default=float) + "\n")


def report(out):
    from scipy.stats import beta
    R = [json.loads(l) for l in open(out)]; G = [r for r in R if "error" not in r]
    up = lambda k, n: beta.ppf(0.95, k + 1, n - k) if n else float("nan")
    lo = lambda k, n: beta.ppf(0.05, k, n - k + 1) if k else 0.0
    verdict = lambda k, n: "PASS" if n and up(k, n) <= 0.02 else "FAIL" if n and lo(k, n) > 0.02 else "UNRESOLVED"   # decision 0069
    k = sum(not r["detrend_passes"] for r in G); n = len(G)
    print(f"C3 held-out on injections: {len(R)} copies, {len(R) - n} errors")
    print(f"(1) second detrending: {k}/{n} fail = {100 * k / max(n, 1):.2f}% (one-sided 95% upper {100 * up(k, n):.2f}%); mark <= 2% upper -> "
          f"{verdict(k, n)}")
    import c3_check as C
    kv = nt = 0
    for r in G:     # O-C at the fixed error scale (timing errors x OC_SCALE), variation called at p <= 1e-3 as in 0084
        tr = [dict(x, oc_err_min=x["oc_err_min"] * OC_SCALE) for x in (r.get("oc_times") or []) if x.get("oc_err_min")]
        o = C.oc_test(tr)
        if not o["testable"]: continue
        nt += 1; kv += o["p_constant_period"] <= 1e-3
    T = range(nt)
    print(f"(3) O-C at scale {OC_SCALE}: {kv}/{len(T)} timing-testable injections called a variation = {100 * kv / max(len(T), 1):.2f}% "
          f"(upper {100 * up(kv, len(T)):.2f}%); mark <= 2% upper -> {verdict(kv, len(T))}")


if __name__ == "__main__":
    if sys.argv[1] == "run": run(*sys.argv[2:6])
    else: report(sys.argv[2])
