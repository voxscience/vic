"""Decisions 0012 and 0032: effect of transit_safe_filter and cadence_count on strong live signals that had no counted transit, and on inverted and scrambled copies of the
same stars. Reads the live database read-only; writes state/cadence/sample.jsonl in the trial root.

  VIC_ROOT=<trial root> python tools/cadence_sample.py <live database> [stars=80]"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import hashlib, json, sqlite3, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
from vic import analyze as A, config, truth
from vic.config import ROOT, STATE
from vic.fetch import plan, download_star
from vic.known import load

def main():
    if str(ROOT) == "/var/lib/vic": sys.exit("use a trial data root, not the live one")
    c = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True); n = int(sys.argv[2]) if len(sys.argv) > 2 else 80; K = load(); pool = ThreadPoolExecutor(8); out = STATE / "cadence" / "sample.jsonl"; out.parent.mkdir(exist_ok=True)
    R = [json.loads(l) for l in open(out)] if out.exists() else []; done = {r["tic"] for r in R}
    S = [t for t, in c.execute("SELECT DISTINCT tic FROM signals WHERE ntr=0 AND snr>=9 AND sde>=7 AND kind='periodic' AND verdict='WEAK' AND rank=1") if t not in K]; S = sorted(S, key=lambda t: hashlib.sha256(f"cad:{t}".encode()).hexdigest())[:n]
    for tic in S:
        if tic in done: continue
        ra, dec, secs, rad, teff = c.execute("SELECT ra, dec, sectors, rad, teff FROM targets WHERE tic=?", (tic,)).fetchone(); row = dict(rad=rad, teff=teff)
        try: lc = download_star(tic, plan(tic, ra, dec, secs), pool)
        except Exception as e: print(tic, "skipped:", repr(e)[:100], flush=True); continue
        r = dict(tic=tic, slow=int(sum(np.median(np.diff(lc["t"][lc["sector"] == s])) * 1440 > 15 for s in np.unique(lc["sector"]))), sectors=int(len(np.unique(lc["sector"])))); z = truth.scramble(lc, tic)
        for name, l in (("real", lc), ("invert", truth.invert(lc)), ("scramble", z)):
            if l is None: continue
            for v, sw in (("off", ()), ("cad", ("cadence_count",)), ("safe", ("transit_safe_filter",)), ("both", ("cadence_count", "transit_safe_filter"))):
                for k in ("cadence_count", "transit_safe_filter"): config.SWITCHES[k] = k in sw
                d = A.prepare(l, row); r[f"{name}_{v}"] = [(round(float(s["period"]), 4), round(float(s["snr"]), 1), s["ntr"], s["verdict"], s["flags"]) for s in A.analyze(tic, d, {}, row, [])[1] if s["kind"] == "periodic"]
        R.append(r); open(out, "a").write(json.dumps(r) + "\n"); print(tic, r["slow"], "of", r["sectors"], "sectors at 30 min", {v: r["real_" + v][:1] for v in ("off", "cad", "safe", "both")}, flush=True)
    k = lambda name: sum(x[3] == "CANDIDATE" for r in R for x in r.get(name, [])); print("stars", len(R), {a: {v: k(f"{a}_{v}") for v in ("off", "cad", "safe", "both")} for a in ("real", "invert", "scramble")}, "CANDIDATEs")

if __name__ == "__main__":
    main()
