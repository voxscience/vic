"""Decision 0032, paired test: injected planets and scrambled copies on stars with 30-minute sectors that no gate uses, searched with and without
cadence_count. The other trial switches stay as VIC_TRIAL_SWITCHES sets them.

  VIC_ROOT=<trial root> python tools/cadence_inject.py [stars=100] [inject=4] [scramble=4]"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import json, sqlite3, sys, numpy as np
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from vic import analyze as A, campaign as C, config, measure, truth
from vic.config import DB, ROOT, STATE
from vic.fetch import plan, download_star
from vic.known import load

def main():
    if str(ROOT) == "/var/lib/vic": sys.exit("use a trial data root, not the live one")
    n, ni, ns = (int(x) for x in (sys.argv[1:] + ["100", "4", "4"][len(sys.argv) - 1:])); out = STATE / "cadence" / "inject.jsonl"; out.parent.mkdir(exist_ok=True)
    R = [json.loads(l) for l in open(out)] if out.exists() else []; done = {r["tic"] for r in R}; gate = {json.loads(l)["tic"] for l in open(STATE / "benchmark.jsonl")}
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); K = load(); pool = ThreadPoolExecutor(8)
    for tic in C.star_order(c):
        if sum(r["slow"] > 0 for r in R) >= n: break
        if tic in gate or tic in done: continue
        row = dict(zip(C.COLS, c.execute(f"SELECT {','.join(C.COLS)} FROM targets WHERE tic=?", (tic,)).fetchone())); p = plan(tic, row["ra"], row["dec"], row["sectors"])
        if not any(x[0] <= 26 and x[1] != "2min" for x in p): continue
        try: lc = download_star(tic, p, pool)
        except Exception as e: print(tic, "skipped:", repr(e)[:100], flush=True); continue
        if lc is None: continue
        S = np.unique(lc["sector"]); slow = int(sum(np.median(np.diff(lc["t"][lc["sector"] == s])) * 1440 > 15 for s in S)); r = dict(tic=tic, slow=slow, sectors=len(S), rows=[]); R.append(r)
        if slow:
            k = min(ns, measure.n_scrambles(lc)) if len(S) <= 3 else ns
            for m, i, d, q, kn in C.copies(lc, row, K.get(tic, []), [("inject", i) for i in range(ni)] + [("scramble", i) for i in range(k)]):
                if d is None or len(d["t"]) < 500: continue
                e = dict(method=m, k=i)
                for v in (False, True):
                    config.SWITCHES["cadence_count"] = v; s = A.analyze(tic, d, lc["meta"], row, kn)[1]; x = "on" if v else "off"
                    if m == "inject": h = truth.match(q, s); e[x] = [bool(h["recovered"]), h["rec_verdict"]]
                    else: e[x] = sum(y["verdict"] == "CANDIDATE" for y in s)
                r["rows"].append(e)
            print(tic, slow, "of", len(S), [(e["method"], e["off"], e["on"]) for e in r["rows"] if e["off"] != e["on"]], flush=True)
        open(out, "a").write(json.dumps(r) + "\n")
    L = [e for r in R for e in r["rows"]]; I = [e for e in L if e["method"] == "inject"]; Z = [e for e in L if e["method"] != "inject"]; ok = lambda h: bool(h[0] and h[1] == "CANDIDATE")
    print("stars", sum(r["slow"] > 0 for r in R), "injected", len(I), {x: sum(ok(e[x]) for e in I) for x in ("off", "on")}, "gained", sum(ok(e["on"]) and not ok(e["off"]) for e in I), "lost", sum(ok(e["off"]) and not ok(e["on"]) for e in I),
          "null copies", len(Z), {x: sum(e[x] for e in Z) for x in ("off", "on")})

if __name__ == "__main__":
    main()
