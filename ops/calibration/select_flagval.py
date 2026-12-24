"""Decision 0067 (trust test A4): independent VALIDATION draw for flag replacements developed on 0066. Each vetting flag is evaluated at the catalogue ephemeris on
TFOP-confirmed planets (TFOPWG CP or KP) and TFOP false positives (FP), P 0.5-30 d, excluding the regression benchmark and
every calibration sample (0058, 0062, 0063, 0064) and the 0066 development set. 300 of each, seed 20261228. Written and hashed before any star is run."""
import json, hashlib, os, time, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
excl = {json.loads(l)["tic"] for l in open("/var/lib/vic/state/benchmark.jsonl")}
for f in ("sample.preregistered.json", "sample_eb.preregistered.json", "sample_fa.preregistered.json", "sample_flow.preregistered.json",
          "sample_eb_leak_0064.preregistered.json", "sample_flagbench_0066.preregistered.json"):
    excl |= {x["tic"] for x in json.load(open(os.path.join(H, f)))["sample"]}
t = pd.read_csv("/var/lib/vic/state/toi.csv"); D = "TFOPWG Disposition"
t = t[t["Period (days)"].between(0.5, 30) & ~t["TIC ID"].isin(excl) & t["Epoch (BJD)"].notna() & t["Duration (hours)"].notna()]
t = t.drop_duplicates("TIC ID")                       # one object per star
rng = np.random.default_rng(20261228); S = []
for lab, disp in (("planet", ("CP", "KP")), ("false_positive", ("FP",))):
    s = t[t[D].isin(disp)]; pool = len(s)
    s = s.sample(frac=1, random_state=rng.integers(1 << 31)).head(300)
    S += [dict(label=lab, tic=int(r["TIC ID"]), toi=str(r["TOI"]), disposition=r[D], period=float(r["Period (days)"]),
               epoch_bjd=float(r["Epoch (BJD)"]), dur_h=float(r["Duration (hours)"]), depth_ppm=float(r["Depth (ppm)"])) for _, r in s.iterrows()]
    print(lab, pool, "eligible stars")
doc = dict(test="FLAG-VALIDATION", decision="0067", created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           population="ExoFOP TOI list: TFOPWG CP/KP (planet) and FP (false_positive), P 0.5-30 d, one TOI per star, not in the benchmark or any calibration sample; 300 each, seed 20261228",
           criterion="per flag: share of planets flagged (A4: <= 2%) and share of false positives flagged (catch rate), Wilson 95%, flags computed by vet() at the catalogue ephemeris",
           sample=S)
out = os.path.join(H, "sample_flagval_0067.preregistered.json"); s = json.dumps(doc, indent=1, sort_keys=True)
open(out, "w").write(s); os.chmod(out, 0o444); print(len(S), "drawn; sha256", hashlib.sha256(s.encode()).hexdigest())
