"""Decision 0080 (trust test A4): fresh VALIDATION draw for the centroid source-offset flag (0080), after 0066/0067 were used.
All TFOP CP/KP left after excluding every earlier pre-registered sample (incl. B2) and the benchmark, and 200 FPs. Each vetting flag is evaluated at the catalogue ephemeris on
Flags evaluated at the catalogue ephemeris. Written and hashed before any star is run."""
import json, hashlib, os, sys, time, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
excl = {json.loads(l)["tic"] for l in open("/var/lib/vic/state/benchmark.jsonl")}
for f in os.listdir(H):
    if f.endswith(".preregistered.json"): excl |= {int(x["tic"]) for x in json.load(open(os.path.join(H, f))).get("sample", []) if "tic" in x}
t = pd.read_csv(sys.argv[1], low_memory=False); D = "TFOPWG Disposition"
t = t[t["Period (days)"].between(0.5, 30) & ~t["TIC ID"].isin(excl) & t["Epoch (BJD)"].notna() & t["Duration (hours)"].notna()]
t = t.drop_duplicates("TIC ID")                       # one object per star
rng = np.random.default_rng(20270103); S = []
for lab, disp in (("planet", ("CP", "KP")), ("false_positive", ("FP",))):
    s = t[t[D].isin(disp)]; pool = len(s)
    s = s.sample(frac=1, random_state=rng.integers(1 << 31)).head(10000 if lab == "planet" else 200)
    S += [dict(label=lab, tic=int(r["TIC ID"]), toi=str(r["TOI"]), disposition=r[D], period=float(r["Period (days)"]),
               epoch_bjd=float(r["Epoch (BJD)"]), dur_h=float(r["Duration (hours)"]), depth_ppm=float(r["Depth (ppm)"])) for _, r in s.iterrows()]
    print(lab, pool, "eligible stars")
doc = dict(test="FLAG-VALIDATION", decision="0080", created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           population="ExoFOP TOI list: TFOPWG CP/KP (planet) and FP (false_positive), P 0.5-30 d, one TOI per star, not in the benchmark or any calibration sample; all remaining CP/KP and 200 FP, seed 20270103",
           criterion="per flag: share of planets flagged (A4: <= 2%) and share of false positives flagged (catch rate), Wilson 95%, flags computed by vet() at the catalogue ephemeris",
           sample=S)
out = os.path.join(H, "sample_flagval_0080.preregistered.json"); s = json.dumps(doc, indent=1, sort_keys=True)
open(out, "w").write(s); os.chmod(out, 0o444); print(len(S), "drawn; sha256", hashlib.sha256(s.encode()).hexdigest())
