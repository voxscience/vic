"""Decision 0083: the full labelled TOI population for flag calibration (every TFOP CP/KP, FP and FA with an ephemeris), split once
into a development part (70%) and a sealed holdout (30%) by sha256 of the TIC ID (deterministic, independent of any result).
  python tools/select_population_0083.py OUT.json"""
import sys, csv, json, time, hashlib, pathlib as _p
R = list(csv.DictReader(open("/var/lib/vic/state/toi.csv")))
LAB = {"CP": "planet", "KP": "planet", "FP": "false_positive", "FA": "false_alarm"}
fl = lambda v: float(v) if v not in ("", None) else None
S = []
for r in R:
    d = r["TFOPWG Disposition"].strip()
    if d not in LAB: continue
    P, E, D = fl(r["Period (days)"]), fl(r["Epoch (BJD)"]), fl(r["Duration (hours)"])
    if not (P and P > 0 and E and D and D > 0): continue
    tic = int(float(r["TIC ID"])); h = int(hashlib.sha256(str(tic).encode()).hexdigest(), 16) % 10
    S.append(dict(tic=tic, toi=r["TOI"], label=LAB[d], disposition=d, period=P, epoch_bjd=E, dur_h=D, depth_ppm=fl(r["Depth (ppm)"]),
                  part="holdout" if h < 3 else "dev"))
S.sort(key=lambda x: (x["tic"], x["toi"]))
doc = dict(test="A4-POPULATION", decision="0083", created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           source="ExoFOP TOI table as cached in state/toi.csv (sha256 below)", toi_csv_sha256=hashlib.sha256(open("/var/lib/vic/state/toi.csv", "rb").read()).hexdigest(),
           split="holdout if int(sha256(str(tic)), 16) % 10 < 3 else dev (all TOIs of one star in the same part)", sample=S)
s = json.dumps(doc, indent=1, sort_keys=True); open(sys.argv[1], "w").write(s); _p.Path(sys.argv[1]).chmod(0o444)
from collections import Counter
print(len(S), dict(Counter((x["label"], x["part"]) for x in S)), "sha256", hashlib.sha256(s.encode()).hexdigest())
