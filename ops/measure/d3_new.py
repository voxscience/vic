"""Hourly: D3 false-alarm test (tools/fap_star.py, unchanged method, 400 nulls) for graded planets whose deciding package lacks D3.
Only planets that could still reach SILVER/GOLD (no FAIL in any other check), on stars with more than one sector (one sector has
no method yet). At most MAX per run, fewest other shortfalls first. Writes state/fap/ like every D3 run."""
import json, sqlite3, subprocess, sys, os
assert os.environ["VIC_ROOT"] == "/var/lib/vic"
MAX = int(sys.argv[1]) if len(sys.argv) > 1 else 3
c = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
one = {t for (t,) in c.execute("SELECT tic FROM targets WHERE nsec=1")}
d = json.load(open("/var/lib/vic/state/evidence/scorecards.json"))
tested = {f[3:].split(".")[0] for f in os.listdir("/var/lib/vic/state/fap") if f.startswith("TIC") and f.endswith(".json") and "_" not in f}
todo = {}
for x in d["cards"]:
    r = x["results"]
    if r.get("D3") != "not measured" or x["tic"] in one or str(x["tic"]) in tested: continue
    if any(v == "FAIL" for v in r.values()): continue
    n = sum(1 for k, v in r.items() if k != "D3" and v != "gold")
    if x["tic"] not in todo or n < todo[x["tic"]][0]: todo[x["tic"]] = (n, x["period"], x["signal_id"])
pick = sorted(todo.items(), key=lambda kv: kv[1][0])[:MAX]
print(len(todo), "planets need D3; running", len(pick), flush=True)
for tic, (n, P, sid) in pick:
    p = subprocess.run(["nice", "-n", "5", "/opt/vic/venv/bin/python", "-W", "ignore", "/opt/vic/current/tools/fap_star.py", str(tic), repr(P), "200"],
                       capture_output=True, text=True, timeout=3600)
    try: res = json.load(open(f"/var/lib/vic/state/fap/TIC{tic}.json")); print(f"TIC {tic} signal {sid} FAP {res['fap']:.4f} ({res['n_exceed']} of {res['n_null']} nulls)", flush=True)
    except Exception: print(f"TIC {tic} signal {sid} FAILED rc={p.returncode} {p.stderr.strip().splitlines()[-1:] }", flush=True)
