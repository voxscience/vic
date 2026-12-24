"""Decision 0077 (trust test C2), draw b (replaces draw a before any star was run: only 37 FPs had a named source, too few for the
catch-rate pass mark). samples for the difference-image offset rule. (a) TFOP-confirmed planets (CP/KP) to measure off-target
calls on planets; (b) TFOP false positives retired as nearby eclipsing binaries whose ExoFOP comment names the source star (TIC id),
to measure the catch rate by separation. P 0.5-30 d, one TOI per star, excluding the regression benchmark and every earlier
calibration and benchmark sample. Labels come from ExoFOP; the samples are used to judge the rule, never to tune it.
Input: the public ExoFOP TOI table (download_toi.php, csv); its sha256 is recorded. Seed 20261230. Written and hashed before any star is run.
Usage: select_diffimg_0077.py <exofop_toi.csv>"""
import json, hashlib, os, re, sys, time, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); src = sys.argv[1]
excl = {json.loads(l)["tic"] for l in open("/var/lib/vic/state/benchmark.jsonl")}
for f in sorted(os.listdir(H)):
    if f.endswith(".preregistered.json"):
        excl |= {int(x["tic"]) for x in json.load(open(os.path.join(H, f))).get("sample", []) if "tic" in x}
t = pd.read_csv(src, low_memory=False); D = "TFOPWG Disposition"
t = t[t["Period (days)"].between(0.5, 30) & ~t["TIC ID"].isin(excl) & t["Epoch (BJD)"].notna() & t["Duration (hours)"].notna()
      & t["Sectors"].notna()].drop_duplicates("TIC ID")
rng = np.random.default_rng(20261230); S = []
row = lambda r, lab, **k: dict(label=lab, tic=int(r["TIC ID"]), toi=str(r["TOI"]), disposition=r[D], period=float(r["Period (days)"]),
                               epoch_bjd=float(r["Epoch (BJD)"]), dur_h=float(r["Duration (hours)"]), depth_ppm=float(r["Depth (ppm)"]),
                               tmag=float(r["TESS Mag"]), **k)
pl = t[t[D].isin(("CP", "KP"))].sample(frac=1, random_state=rng.integers(1 << 31)).head(130)
S += [row(r, "planet") for _, r in pl.iterrows()]
fp = t[t[D].eq("FP") & t["Comments"].fillna("").str.contains(r"\bNEB\b|nearby eclips", case=False, regex=True)].copy()
def src_tic(r):      # first 6-10 digit number in the comment that is not the target's own TIC id (the named source), else None
    for m in re.findall(r"(?<![\d.])(\d{6,10})(?![\d.])", str(r["Comments"])):
        if m != str(r["TIC ID"]): return int(m)
fp["src"] = fp.apply(src_tic, axis=1)
fp = fp.sample(frac=1, random_state=rng.integers(1 << 31))
S += [row(r, "neb", source_tic=(None if pd.isna(r["src"]) else int(r["src"])), comment=str(r["Comments"])[:200]) for _, r in fp.iterrows()]
print("planets", len(pl), "| NEB FPs", len(fp), "of which with a named source", int(fp["src"].notna().sum()))
doc = dict(test="C2-DIFFIMG", decision="0077", created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           source_table_sha256=hashlib.sha256(open(src, "rb").read()).hexdigest(),
           population="ExoFOP TOI table: TFOPWG CP/KP (planet, 130) and FP retired as a nearby eclipsing binary (neb, all eligible; source_tic where the comment names it), P 0.5-30 d, one TOI per star, not in the benchmark or any earlier sample; seed 20261230; draw b",
           criterion="off-target calls on planets: one-sided 95% upper bound <= 5% (decision 0069); catch rate on neb with a named source at >= 21 arcsec: lower 95% bound >= 70%; overall neb catch rate and by separation reported",
           sample=S)
out = os.path.join(H, "sample_diffimg_0077b.preregistered.json"); s = json.dumps(doc, indent=1, sort_keys=True)
open(out, "w").write(s); os.chmod(out, 0o444); print(len(S), "drawn; sha256", hashlib.sha256(s.encode()).hexdigest())
