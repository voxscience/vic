"""Measure the two-transit track (decision 0030) on its own sample: completeness from injected planets with exactly two transits in the
data, false alarms from inverted and scrambled copies of the same stars. Trial data root only; writes no signals.

  VIC_ROOT=<trial root> python tools/duo_track.py [stars=150]      -> state/duo/track.jsonl (resumable)"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import hashlib, json, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
from vic import analyze as A, truth, config
from vic.config import ROOT, STATE, TRUTH
from vic.db import connect
from vic.fetch import plan, download_star
from vic.known import load

def two_transits(lc, rad, teff, tic, tries=400):
    """truth.inject with a period of 20 d or more drawn until exactly two transits are in the data; radius 2-11 Re."""
    keep = dict(TRUTH); base = float(lc["t"].max() - lc["t"].min()); real = truth._rng
    try:
        TRUTH.update(p_min_d=20.0, p_max_d=max(21.0, base * 0.95), rp_min_re=2.0, rp_max_re=11.0)
        for k in range(tries):
            truth._rng = lambda t, m, j=0, k=k: np.random.default_rng(int(hashlib.sha256(f"duo:{tic}:{k}".encode()).hexdigest()[:8], 16))
            # the period must reach past base/2, where truth.inject stops: widen by presenting twice the baseline
            g = truth._rng(tic, "duo"); P = float(np.exp(g.uniform(np.log(20), np.log(max(21, base * 0.95))))); t0 = float(lc["t"].min() + g.uniform(0, P)); t = lc["t"]
            ph = ((t - t0) / P + 0.5) % 1 - 0.5; n = np.unique(np.round((t - t0) / P)[np.abs(ph) * P < 0.1])
            if len(n) == 2: return P, t0, float(np.exp(g.uniform(np.log(2), np.log(11)))), float(g.uniform(0, 0.8))
    finally: TRUTH.clear(); TRUTH.update(keep); truth._rng = real
    return None

def put_in(lc, P, t0, rp, b, rad, teff):
    import batman
    m = rad if rad < 1.5 else 1.2; a = (m * (P / 365.25) ** 2) ** (1 / 3) * 215.032 / rad; p = batman.TransitParams(); p.t0, p.per, p.rp, p.a, p.inc, p.ecc, p.w = t0, P, rp / 109.1 / rad, a, float(np.degrees(np.arccos(b / a))), 0.0, 90.0
    p.u, p.limb_dark = [float(np.interp(teff, truth._TEFF, truth._U1)), float(np.interp(teff, truth._TEFF, truth._U2))], "quadratic"; out = truth._copy(lc); f = np.ones(len(lc["t"]))
    for s in np.unique(lc["sector"]):
        k = lc["sector"] == s; f[k] = batman.TransitModel(p, lc["t"][k], supersample_factor=5, exp_time=float(np.median(np.diff(lc["t"][k])))).light_curve(p)
    out["f"] = lc["f"] * f; return out, float(1 - f.min())

def main():
    if str(ROOT) == "/var/lib/vic": sys.exit("use a trial data root, not the live one")
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 150; config.SWITCHES.update(duotransit=True, transit_safe_filter=True); c = connect(); known = load(); pool = ThreadPoolExecutor(8); out = STATE / "duo" / "track.jsonl"; out.parent.mkdir(exist_ok=True)
    done = {json.loads(l)["tic"] for l in open(out)} if out.exists() else set()
    S = sorted(c.execute("SELECT t.tic, t.ra, t.dec, t.sectors, t.tmag, t.rad, t.teff FROM targets t JOIN results r ON r.tic=t.tic WHERE t.tmag<13.5 AND t.rad BETWEEN 0.1 AND 2 AND r.baseline_d>60").fetchall(), key=lambda r: hashlib.sha256(f"duo:{r[0]}".encode()).hexdigest())[:n]
    for i, (tic, ra, dec, secs, tmag, rad, teff) in enumerate(S, 1):
        if tic in done: continue
        try: lc = download_star(tic, plan(tic, ra, dec, secs), pool)
        except Exception as e: print(tic, "skipped:", repr(e)[:100], flush=True); continue
        if len(np.unique(lc["sector"])) < 2: continue
        row = dict(rad=rad, teff=teff or 5500); K = known.get(tic, []); duo = lambda l, k: [s for s in A.analyze(tic, A.prepare(l, row), {}, row, k)[1] if s["kind"] == "duo"]
        r = dict(tic=tic, tmag=tmag, rad=rad); clean = truth.mask_known_raw(lc, K); x = two_transits(clean, rad, row["teff"], tic); r["real"] = len(duo(lc, K))
        r["invert"] = len(duo(truth.invert(clean), [])); z = truth.scramble(clean, tic); r["scramble"] = None if z is None else len(duo(z, []))
        if x:
            l, dep = put_in(clean, *x, rad, row["teff"]); d = duo(l, []); P = x[0]; hit = bool(d) and any(abs(((s["t0"] - 2457000 - x[1]) / P + 0.5) % 1 - 0.5) * P < 0.2 for s in d)
            r.update(P=P, rp=x[2], depth_ppm=dep * 1e6, found=hit, snr=d[0]["snr"] if hit else None, period_listed=hit and any(abs(float(q) / P - 1) < 0.01 for s in d for q in s["periods"]))
        open(out, "a").write(json.dumps(r) + "\n"); print(i, r, flush=True)
    R = [json.loads(l) for l in open(out)]; J = [r for r in R if "found" in r]
    print("stars", len(R), "injected", len(J), "found", sum(r["found"] for r in J), "| deeper than 1000 ppm", sum(r["found"] for r in J if r["depth_ppm"] > 1000), "of", sum(r["depth_ppm"] > 1000 for r in J), "| false alarms: inverted", sum(r["invert"] for r in R), "scrambled", sum(r["scramble"] or 0 for r in R), "of", sum(r["scramble"] is not None for r in R), "| on real data", sum(r["real"] for r in R))

if __name__ == "__main__":
    main()
