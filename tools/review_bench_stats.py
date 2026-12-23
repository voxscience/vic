"""Summarise review_bench.jsonl: how often each review rule rejects known planets/TOIs, and what-if under candidate rules."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import json, re, sys, collections, pathlib
f = pathlib.Path(vpath("state")) / (sys.argv[1] if len(sys.argv) > 1 else "review_bench.jsonl")
L = [json.loads(l) for l in open(f)]
L = [x for x in L if x["status"] not in ("SKIP", "ERROR")]
n = len(L)
print(f"objects reviewed: {n}")
print("status:", dict(collections.Counter(x["status"] for x in L)))
rule = collections.Counter()
only = collections.Counter()
for x in L:
    keys = set()
    for r in x["reasons"]:
        k = re.sub(r"[\d\.\-e+x]+", "#", r.split(":")[0])[:60]
        if "Gaia" in r: k = "Gaia neighbour could cause dip"
        elif "density" in r: k = "density mismatch"
        elif "sectors" in r: k = "sector depth differs"
        elif "radius" in r: k = "radius > 16 Re"
        elif "sigma" in r: k = "fitted depth < 7 sigma"
        keys.add(k)
    for k in keys: rule[k] += 1
    if len(keys) == 1: only[next(iter(keys))] += 1
print("rule fires on (of known objects):")
for k, v in rule.most_common(): print(f"  {k}: {v} ({100*v/n:.0f}%), sole reason for {only[k]}")
# what-if: proposed rules
def new_ok(x):
    r = []
    if (x.get("depth_snr") or 0) < 7: r.append("snr")
    if x.get("sector_p") is not None and x["sector_p"] < 1e-6: r.append("sector")
    if x.get("rho_max_ratio") is not None and x["rho_max_ratio"] < 1 / 6: r.append("density")
    if (x.get("rp_re") or 0) > 22: r.append("radius")
    return r
w = collections.Counter(); passed = 0
for x in L:
    r = new_ok(x)
    passed += not r
    for k in r: w[k] += 1
print(f"what-if (Gaia as warning, density b=0 bound <1/6, sector p<1e-6, radius>22): pass {passed}/{n} ({100*passed/n:.0f}%); fires: {dict(w)}")
sp = sorted(x["sector_p"] for x in L if x.get("sector_p") is not None)
print("sector p quantiles:", [f"{sp[int(q*(len(sp)-1))]:.1e}" for q in (0.05, 0.1, 0.25, 0.5)] if sp else None)
rm = sorted(x["rho_max_ratio"] for x in L if x.get("rho_max_ratio") is not None)
print("rho_max/rho_cat quantiles:", [f"{rm[int(q*(len(rm)-1))]:.2f}" for q in (0.02, 0.05, 0.1, 0.5)] if rm else None)
