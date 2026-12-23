"""Hourly: S5 secondary-eclipse false-alarm test (decision 0053, tools/secondary_fap.py, 1000 wrong-period nulls) for graded
planets whose deciding package lacks it. Only planets with no FAIL in any other check. GOLD and provisional first, then fewest
other shortfalls. ~20 s per planet. Writes state/secondary/. Uses the live release's tool once it has one, else v4-next."""
import json, sqlite3, subprocess, sys, os, pathlib
assert os.environ["VIC_ROOT"] == "/var/lib/vic"
MAX = int(sys.argv[1]) if len(sys.argv) > 1 else 10
TOOL = next(p for p in ("/opt/vic/current/tools/secondary_fap.py", "/opt/vic/v4next/tools/secondary_fap.py") if os.path.exists(p))
S = pathlib.Path("/var/lib/vic/state/secondary"); S.mkdir(exist_ok=True)
d = json.load(open("/var/lib/vic/state/evidence/scorecards.json"))
todo = {}
for x in d["cards"]:
    r = x["results"]; key = (x["tic"], round(x["period"], 4))
    if (S / f"TIC{x['tic']}_P{key[1]:.4f}.json").exists(): continue
    if any(v == "FAIL" for k, v in r.items() if k != "S5"): continue
    rank = {"GOLD": 0, "SILVER": 1, "BRONZE": 2}.get(x["tier"], 3)
    n = (rank, sum(1 for k, v in r.items() if k != "S5" and v != "gold"))
    if key not in todo or n < todo[key][0]: todo[key] = (n, x["period"], x["signal_id"])
pick = sorted(todo.items(), key=lambda kv: kv[1][0])[:MAX]
print(len(todo), "planets need S5; running", len(pick), flush=True)
for (tic, _), (n, P, sid) in pick:
    env = dict(os.environ, VIC_DEV="1") if TOOL.startswith("/opt/vic/v4next") else os.environ
    p = subprocess.run(["nice", "-n", "5", "/opt/vic/venv/bin/python", "-W", "ignore", TOOL, str(tic), repr(P), "1000"],
                       capture_output=True, text=True, timeout=1800, env=env)
    f = S / f"TIC{tic}_P{P:.4f}.json"
    if f.exists(): j = json.load(open(f)); print(f"TIC {tic} signal {sid} S5 FAP {j['fap']:.3f} (secondary {j['s_obs']:.2f} sigma, null median {j['null_median']:.2f})", flush=True)
    else: print(f"TIC {tic} signal {sid} FAILED rc={p.returncode} {p.stderr.strip().splitlines()[-1:]}", flush=True)
