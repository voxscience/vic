"""Run the per-star false-alarm test (production tools/fap_star.py, 200 scrambled + 200 inverted-scrambled nulls)
for every outbox signal that has no failing criterion in the evidence scorecard, closest to GOLD first.
Each result is kept per signal as state/fap/TIC<tic>_P<period>.json (fap_star itself writes TIC<tic>.json)."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import json, shutil, subprocess, pathlib, time
STATE = pathlib.Path(vpath("state")); FAP = STATE / "fap"
cards = json.load(open(STATE / "evidence" / "scorecards.json"))["cards"]
todo = [x for x in cards if "FAIL" not in x["results"].values() and x["results"].get("D3") != "gold"]
import sys
if "reverse" in sys.argv: todo = todo[::-1]          # second worker starts from the other end
LOCK = FAP / "locks"; LOCK.mkdir(exist_ok=True)
print(len(todo), "signals to test", flush=True)
for x in todo:
    tic, P = x["tic"], x["period"]
    dest = FAP / f"TIC{tic}_P{P:.4f}.json"
    if dest.exists(): continue
    try: (LOCK / f"TIC{tic}").mkdir()                  # one worker per star (fap_star writes TIC<tic>.json)
    except FileExistsError: continue
    t0 = time.time()
    r = subprocess.run([sys.executable, "-W", "ignore", str(pathlib.Path(__file__).resolve().parent / "fap_star.py"),
                        str(tic), str(P), "200"], cwd=vpath(""), capture_output=True, text=True)
    src = FAP / f"TIC{tic}.json"
    if r.returncode == 0 and src.exists() and abs(json.load(open(src)).get("period", 0) / P - 1) < 1e-3:
        shutil.copy2(src, dest)
        for ext in (".ecsv", ".md"):
            s = FAP / f"TIC{tic}{ext}"
            if s.exists(): shutil.copy2(s, FAP / f"TIC{tic}_P{P:.4f}{ext}")
        j = json.load(open(dest))
        print(f"TIC {tic} P={P}: FAP {j.get('fap')} (SNR {j.get('candidate_snr', j.get('snr'))}, nulls {j.get('n_null')}) "
              f"{round((time.time() - t0) / 60, 1)} min", flush=True)
    else:
        msg = (r.stdout + r.stderr).strip().splitlines()[-1:]
        print(f"TIC {tic} P={P}: FAILED rc={r.returncode} {msg}", flush=True)
        try: (LOCK / f"TIC{tic}").rmdir()               # release, so a failed test can be retried
        except OSError: pass
        if any("CodeNotCommitted" in s for s in msg):
            print("STOP: production tree has uncommitted changes; the code-version guard refuses runs. Fix, then rerun.", flush=True)
            break
        continue
    try: (LOCK / f"TIC{tic}").rmdir()
    except OSError: pass
print("done", flush=True)
