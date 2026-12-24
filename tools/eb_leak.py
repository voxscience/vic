"""Decision 0064, trial step 2: paired binary-leakage test. Each pre-registered EB is searched twice on the same light curve,
harmonic_prewhiten off and on; outcome: periodic CANDIDATE at the catalogue period or its 1/2, 2x alias. McNemar exact test,
one-sided: does prewhitening make binaries CANDIDATE more often? Never on the live root.
  VIC_ROOT=<trial root> python tools/eb_leak.py SAMPLE.json OUT.json"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys, json
from math import comb
from concurrent.futures import ThreadPoolExecutor
from vic.config import ROOT, SWITCHES
from vic.db import connect
from vic.fetch import plan, download_star
from vic.analyze import prepare, analyze
from vic import campaign
assert "/var/lib/vic" not in str(ROOT)
S = json.load(open(sys.argv[1]))["sample"]; out = sys.argv[2]
done = {r["tic"]: r for r in json.load(open(out))} if _p.Path(out).exists() else {}
live = __import__("sqlite3").connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
c = connect()
def cand(sigs, P): return any(s["kind"] == "periodic" and s["verdict"] == "CANDIDATE" and any(abs(s["period"] / (P * n) - 1) < 0.01 for n in (1, .5, 2)) for s in sigs)
with ThreadPoolExecutor(12) as pool:
    for x in S:
        if x["tic"] in done: continue
        r = c.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (x["tic"],)).fetchone() or \
            live.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (x["tic"],)).fetchone()
        rec = dict(tic=x["tic"], period=x["period"])
        try:
            row = dict(zip(campaign.COLS, r)); lc = download_star(x["tic"], plan(x["tic"], row["ra"], row["dec"], row["sectors"]), pool)
            for k, on in (("off", False), ("on", True)):
                SWITCHES["harmonic_prewhiten"] = on
                d = prepare(lc, row); _, sigs, _ = analyze(x["tic"], d, lc["meta"], row, [])
                rec[k] = cand(sigs, x["period"]); rec[k + "_flags"] = [s["flags"] for s in sigs if s["kind"] == "periodic" and any(abs(s["period"] / (x["period"] * n) - 1) < 0.01 for n in (1, .5, 2))][:2]
        except Exception as e: rec["error"] = repr(e)[:200]
        done[x["tic"]] = rec; json.dump(list(done.values()), open(out, "w"), indent=1); print(rec, flush=True)
R = [r for r in done.values() if "error" not in r]
b = sum(r["on"] and not r["off"] for r in R); cc = sum(r["off"] and not r["on"] for r in R)
p = sum(comb(b + cc, k) for k in range(b, b + cc + 1)) / 2 ** (b + cc) if b + cc else 1.0
print(f"n={len(R)} errors={len(done) - len(R)}; CANDIDATE off {sum(r['off'] for r in R)}, on {sum(r['on'] for r in R)}; "
      f"only-on {b}, only-off {cc}; McNemar one-sided p={p:.4f} -> {'FAIL (more leakage)' if p < 0.05 else 'pass'}")
