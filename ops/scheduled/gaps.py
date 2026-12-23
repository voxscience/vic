"""Per outbox package: what keeps it from GOLD, split into real shortfalls and missing measurements (decision 0041 T2).
Read-only. python gaps.py [--list]"""
import json, collections, sys, sqlite3
d = json.load(open("/var/lib/vic/state/evidence/scorecards.json"))
# A measurement that was run but could not decide is not "missing": it is a real (unresolved) result.
_db = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
FFI_TRIED = {r[0] for r in _db.execute("SELECT DISTINCT signal_id FROM ffi_diff WHERE source='signal'")}
ONE_SECTOR = {r[0] for r in _db.execute("SELECT tic FROM targets WHERE nsec=1")}
def gaps(x):
    e, g = x["evidence"], []
    for k in x["short_of_gold"]:
        r = x["results"][k]
        miss = r == "not measured" or (k == "A2" and e.get("diff_sigma") is None) or (k == "S4" and not e.get("rstar_known"))
        if miss and k == "A2" and x["signal_id"] in FFI_TRIED: miss, r = False, "tried, inconclusive"
        if miss and k == "D3" and x["tic"] in ONE_SECTOR: miss, r = False, "no method yet (one sector)"
        g.append((k, "missing" if miss else r))
    return g
def summary():
    out = dict(utc=d["utc"], tiers=dict(collections.Counter(x["tier"] for x in d["cards"])), only_missing=[], no_fail=0, missing=collections.Counter())
    for x in d["cards"]:
        if x["tier"] == "GOLD": continue
        g = gaps(x); out["missing"].update(k for k, r in g if r == "missing")
        if g and all(r == "missing" for _, r in g): out["only_missing"].append((x["tier"], x["tic"], x["signal_id"], [k for k, _ in g]))
        if not any(r == "FAIL" for _, r in g): out["no_fail"] += 1
    out["missing"] = dict(out["missing"].most_common()); return out
if __name__ == "__main__":
    s = summary(); print(s["utc"], s["tiers"], "| held back only by missing data:", len(s["only_missing"]), "| no FAIL:", s["no_fail"], "| missing:", s["missing"])
    if "--list" in sys.argv:
        for x in s["only_missing"]: print(*x)
