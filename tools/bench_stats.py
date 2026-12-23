import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import json, numpy as np, pandas as pd
rows = [json.loads(l) for l in open(vpath("state/benchmark.jsonl"))]
obj = pd.DataFrame([r for r in rows if "obj" in r]); star = pd.DataFrame([r for r in rows if "extra_candidates" in r])
out = {}
out["stars"] = len(star); out["known_objects"] = len(obj)
out["recovered_any_verdict"] = int(obj.found.sum()); out["recovered_as_candidate"] = int(obj.as_candidate.sum())
for lo, hi in ((0, 500), (500, 1000), (1000, 3000), (3000, 1e9)):
    m = obj.depth.between(lo, hi)
    out[f"depth {int(lo)}-{int(hi) if hi < 1e9 else 'max'} ppm"] = f"{int(obj[m].found.sum())}/{int(m.sum())} found, {int(obj[m].as_candidate.sum())} as CANDIDATE"
out["stars_with_extra_candidate"] = int((star.extra_candidates > 0).sum()); out["extra_candidates_total"] = int(star.extra_candidates.sum())
print(json.dumps(out, indent=1))
nf = obj[obj.found & ~obj.as_candidate]
print("found but not CANDIDATE, by flag:", nf["flags"].fillna("").str.split(",").explode().value_counts().head(8).to_dict())
json.dump(out, open(vpath("state/benchmark_summary.json"), "w"), indent=1)
