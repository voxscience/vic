"""Blind benchmark on stars with known transiting planets/candidates (known-object masking OFF).
Measures: fraction of known objects recovered as CANDIDATE (vs expected SNR), and how many extra
CANDIDATE signals not matching anything known appear per star (an upper bound on the false-alarm rate)."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, json, sqlite3, random, numpy as np, pandas as pd, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from concurrent.futures import ThreadPoolExecutor
from vic.fetch import plan, download_star
from vic.analyze import prepare, analyze
from vic.known import load, alias
db = sqlite3.connect(vpath("state/vic.db"))
known = load()
toi = pd.read_csv(vpath("state/toi.csv"))
good = toi[toi["TFOPWG Disposition"].isin(["CP", "KP", "PC"]) & toi["Period (days)"].between(0.5, 40)]
hosts = list(set(good["TIC ID"]) & {r[0] for r in db.execute("select tic from targets where sectors is not null")})
random.seed(2026); sample = random.sample(hosts, min(int(sys.argv[1]) if len(sys.argv) > 1 else 200, len(hosts)))
rows = []
out = open(vpath("state/benchmark.jsonl"), "w")
with ThreadPoolExecutor(12) as pool:
    for i, tic in enumerate(sample):
        try:
            ra, dec, sec, rad, teff = db.execute("select ra,dec,sectors,rad,teff from targets where tic=?", (tic,)).fetchone()
            lc = download_star(tic, plan(tic, ra, dec, sec), pool)
            if lc is None: continue
            d = prepare(lc)
            _, sigs, _ = analyze(tic, d, lc["meta"], dict(rad=rad, teff=teff), [])
            kn = [k for k in known.get(tic, []) if "false positive" not in k["toi"]]
            for k in kn:
                if not str(k["toi"]).startswith("TOI-") or " " in str(k["toi"]): continue
                try: kp = float(k["period"])
                except (TypeError, ValueError): continue
                if not (0.5 <= kp <= 40): continue
                hit = [s for s in sigs if s["kind"] == "periodic" and alias(s["period"], kp) == ""]
                r = dict(tic=tic, obj=k["toi"], P=kp, depth=float(toi.loc[toi.TOI == float(k["toi"][4:]), "Depth (ppm)"].iloc[0]) if (toi.TOI == float(k["toi"][4:])).any() else None,
                         found=bool(hit), as_candidate=bool(hit and hit[0]["verdict"] in ("CANDIDATE",)),
                         snr=hit[0]["snr"] if hit else None, flags=hit[0]["flags"] if hit else None)
                rows.append(r); out.write(json.dumps(r) + "\n")
            extra = [s for s in sigs if s["kind"] == "periodic" and s["verdict"] == "CANDIDATE"
                     and not any(alias(s["period"], k["period"]) is not None for k in kn)]
            out.write(json.dumps(dict(tic=tic, extra_candidates=len(extra), extra_periods=[round(s["period"], 4) for s in extra])) + "\n"); out.flush()
            if i % 10 == 0: print(i, "stars done", flush=True)
        except Exception as e:
            print("err", tic, e, flush=True)
print("done", flush=True)
