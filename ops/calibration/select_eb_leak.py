"""Decision 0064, trial step 2: independent eclipsing-binary sample for the binary-leakage test of harmonic prewhitening.
TESS EB catalogue (Prsa et al. 2022, sectors 1-26) with the 0062 filters (P 1-30 d, primary depth 0.0003-0.05, morphology
< 0.6, Tmag 9-12.5), stars with 2-minute data in Vic's target list, excluding the regression benchmark and every calibration
sample (0058, 0062 EB/FA, 0063 hosts); 100 drawn with seed 20261226. Written and hashed before any star is run."""
import json, hashlib, io, os, sqlite3, time, requests, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
excl = {json.loads(l)["tic"] for l in open("/var/lib/vic/state/benchmark.jsonl")}
for f in ("sample.preregistered.json", "sample_eb.preregistered.json", "sample_fa.preregistered.json", "sample_flow.preregistered.json"):
    excl |= {x["tic"] for x in json.load(open(os.path.join(HERE, f)))["sample"]}
live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
two = {t for (t,) in live.execute("select tic from targets where nsec >= 1")}
for i in range(4):
    try:
        eb = pd.read_csv(io.StringIO(requests.get("https://archive.stsci.edu/hlsps/tess-ebs/hlsp_tess-ebs_tess_lcf-ffi_s0001-s0026_tess_v1.0_cat.csv", timeout=300).text)); break
    except Exception as e: print("MAST retry", e); time.sleep(30 * (i + 1))
eb = eb[eb.period.between(1, 30) & eb.prim_depth_pf.between(0.0003, 0.05) & (eb.morph_coeff < 0.6) & eb.Tmag.between(9, 12.5)
        & ~eb.tess_id.isin(excl) & eb.tess_id.isin(two)]
pool = len(eb.drop_duplicates("tess_id"))
eb = eb.drop_duplicates("tess_id").sample(frac=1, random_state=np.random.default_rng(20261226).integers(1 << 31)).head(100)
S = [dict(label="eclipsing_binary", tic=int(r.tess_id), period=float(r.period), epoch_bjd=float(r.bjd0), depth_frac=float(r.prim_depth_pf),
          morph=float(r.morph_coeff), tmag=float(r.Tmag)) for r in eb.itertuples()]
doc = dict(test="EB-LEAK", decision="0064", created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           population=f"TESS EB catalogue, 0062 filters, 2-min data, not benchmark or any calibration sample: {pool} eligible; 100 drawn, seed 20261226",
           criterion="periodic CANDIDATE at the catalogue period (or 1/2, 2x) with harmonic_prewhiten on vs off, paired; McNemar exact, one-sided 5%",
           sample=S)
out = os.path.join(HERE, "sample_eb_leak_0064.preregistered.json"); s = json.dumps(doc, indent=1, sort_keys=True)
open(out, "w").write(s); os.chmod(out, 0o444); print(pool, "eligible;", len(S), "drawn; sha256", hashlib.sha256(s.encode()).hexdigest())
