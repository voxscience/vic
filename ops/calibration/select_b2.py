"""Trust test B2 (decision 0060/0069): second blind calibration sample, drawn by the same rules as 0058 (this file is select.py with
only the exclusions and seed changed). Excludes the gate benchmark AND every earlier pre-registered sample (0058/0062/0063/0064/
0066/0067/0077/A5/...), since samples used to develop or judge rules cannot test them again. Numpy seed 20270102.
Original header follows. Blind calibration (decision 0058), step 1: PRE-REGISTERED sample. Written once, hashed, logged before any star is run.

Population: ExoFOP TOI list (state/toi.csv), TFOPWG disposition CP or KP (planets) vs FP (false positives), restricted to the
regime of Vic's GOLD candidates: period 1-30 d, depth 300-5000 ppm, Tmag 9-12.5 (TIC). Stars used by the regression gate's
benchmark are excluded (they shaped the rules, so they cannot test them). One TOI per star. 60 + 60, numpy seed 20261223."""
import sys
import json, hashlib, numpy as np, pandas as pd
from astroquery.mast import Catalogs
t = pd.read_csv("/var/lib/vic/state/toi.csv")
bench = {json.loads(l)["tic"] for l in open("/var/lib/vic/state/benchmark.jsonl")}
import os; H = os.path.dirname(os.path.abspath(__file__))
for f in os.listdir(H):
    if f.endswith(".preregistered.json"): bench |= {int(x["tic"]) for x in json.load(open(os.path.join(H, f))).get("sample", []) if "tic" in x}
t = t[t["TFOPWG Disposition"].isin(["CP", "KP", "FP"]) & t["Period (days)"].between(1, 30) & t["Depth (ppm)"].between(300, 5000)]
t = t[~t["TIC ID"].isin(bench)]
multi = t.groupby("TIC ID").size(); t = t[t["TIC ID"].isin(multi[multi == 1].index)]     # one TOI per star: no masking questions
rng = np.random.default_rng(20270102); picks = []
for lab, disp in (("planet", ["CP", "KP"]), ("false_positive", ["FP"])):
    pool = t[t["TFOPWG Disposition"].isin(disp)].sample(frac=1, random_state=rng.integers(1 << 31)).reset_index(drop=True)
    got = []
    for i in range(0, len(pool), 200):
        chunk = pool.iloc[i:i + 200]
        tic = Catalogs.query_criteria(catalog="Tic", ID=[int(x) for x in chunk["TIC ID"]]).to_pandas()[["ID", "Tmag", "ra", "dec", "Teff", "rad"]]
        tic["ID"] = tic["ID"].astype(int); m = chunk.merge(tic, left_on="TIC ID", right_on="ID")
        m = m[m["Tmag"].between(9, 12.5)]
        got += m.to_dict("records")
        if len(got) >= 60: break
    picks += [dict(label=lab, tic=int(r["TIC ID"]), toi=str(r["TOI"]), disposition=r["TFOPWG Disposition"], period=float(r["Period (days)"]),
                   epoch_bjd=float(r["Epoch (BJD)"]), dur_h=float(r["Duration (hours)"]), depth_ppm=float(r["Depth (ppm)"]), tmag=float(r["Tmag"]),
                   ra=float(r["ra"]), dec=float(r["dec"]), teff=None if r["Teff"] != r["Teff"] else float(r["Teff"]),
                   rad=None if r["rad"] != r["rad"] else float(r["rad"])) for r in got[:60]]
doc = dict(decision="B2 (0060, 0069; same rules as 0058)", test="B2", created_utc=pd.Timestamp.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), seed=20270102,
           population="ExoFOP TOI list, TFOPWG CP/KP vs FP, P 1-30 d, depth 300-5000 ppm, Tmag 9-12.5, one TOI per star, gate benchmark stars and every earlier pre-registered sample excluded",
           analysis_plan=["Each star is searched, reviewed, deep-checked and measured by the live release exactly as a new star would be, with its own TOI "
                          "removed from Vic's known-object list and ExoFOP look-ups for the star returning nothing (blind).",
                          "Primary metric: share of false positives graded GOLD (all checks except K1, which reads the TOI catalogue). Reported with a "
                          "95% Wilson interval, with and without K2 (eclipsing-binary catalogue).",
                          "Secondary: share of planets graded GOLD; outcome at each stage for both groups."],
           sample=picks)
s = json.dumps(doc, indent=1, sort_keys=True); out = os.path.join(H, "sample_b2.preregistered.json"); open(out, "w").write(s); os.chmod(out, 0o444)
print(hashlib.sha256(s.encode()).hexdigest(), sum(p["label"] == "planet" for p in picks), sum(p["label"] == "false_positive" for p in picks))
