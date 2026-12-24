"""Decision 0062: pre-registered samples for the EB and FA calibration tests. Written and hashed before any star is run.
EB: TESS EB catalogue (Prsa et al. 2022, sectors 1-26), period 1-30 d, primary depth 0.0003-0.05, morphology < 0.6 (detached),
Tmag 9-12.5; 60 drawn with seed 20261224. FA: every ExoFOP TOI with TFOPWG disposition FA and period 1-30 d.
Both exclude the stars of the regression benchmark and of the first calibration sample."""
import json, hashlib, io, os, sys, time, requests, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
bench = {json.loads(l)["tic"] for l in open("/var/lib/vic/state/benchmark.jsonl")}
first = {x["tic"] for x in json.load(open(os.path.join(HERE, "sample.preregistered.json")))["sample"]}
excl = bench | first
eb = pd.read_csv(io.StringIO(requests.get("https://archive.stsci.edu/hlsps/tess-ebs/hlsp_tess-ebs_tess_lcf-ffi_s0001-s0026_tess_v1.0_cat.csv", timeout=300).text))
eb = eb[eb.period.between(1, 30) & eb.prim_depth_pf.between(0.0003, 0.05) & (eb.morph_coeff < 0.6) & eb.Tmag.between(9, 12.5) & ~eb.tess_id.isin(excl)]
eb = eb.drop_duplicates("tess_id").sample(frac=1, random_state=np.random.default_rng(20261224).integers(1 << 31)).head(60)
ebs = [dict(label="eclipsing_binary", tic=int(r.tess_id), period=float(r.period), epoch_bjd=float(r.bjd0), depth_frac=float(r.prim_depth_pf),
            morph=float(r.morph_coeff), tmag=float(r.Tmag), ra=float(r.ra), dec=float(r.dec)) for r in eb.itertuples()]
t = pd.read_csv("/var/lib/vic/state/toi.csv")
fa = t[(t["TFOPWG Disposition"] == "FA") & t["Period (days)"].between(1, 30) & ~t["TIC ID"].isin(excl)].drop_duplicates("TIC ID")
fas = [dict(label="false_alarm", tic=int(r["TIC ID"]), toi=str(r["TOI"]), period=float(r["Period (days)"]), epoch_bjd=float(r["Epoch (BJD)"]),
            dur_h=float(r["Duration (hours)"]), depth_ppm=float(r["Depth (ppm)"])) for _, r in fa.iterrows()]
for name, rows, pop in (("eb", ebs, "TESS EB catalogue, P 1-30 d, depth 0.03-5%, morph < 0.6, Tmag 9-12.5, seed 20261224, n=60"),
                        ("fa", fas, "ExoFOP TOIs with TFOPWG FA, P 1-30 d, all")):
    doc = dict(decision="0062", test=name.upper(), created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), population=pop,
               blinding="known-object lists and ExoFOP hidden as in 0058; for EB, the EB catalogue entries are hidden from known.csv too",
               criterion="0 objects graded top tier (K1 and, for EB, K2 excluded); every outcome reported with the rule that decided it",
               sample=rows)
    s = json.dumps(doc, indent=1, sort_keys=True); p = os.path.join(HERE, f"sample_{name}.preregistered.json"); open(p, "w").write(s)
    print(name, len(rows), hashlib.sha256(s.encode()).hexdigest())
