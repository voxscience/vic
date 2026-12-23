import json, requests, pandas as pd
j = requests.get("https://exofop.ipac.caltech.edu/tess/target.php?id=160585062&json", timeout=60).json()
for t in j.get("tois", []):
    print("TOI:", {k: t.get(k) for k in ("toi", "period", "epoch", "depth_ppm", "duration", "comments") if t.get(k)})
for p in j.get("planet_parameters", []):
    if p.get("per"): print("params:", p.get("name"), p.get("toi"), "P", p.get("per"), "epoch", p.get("epoch"), "dur", p.get("dur"), "dep", p.get("dep_p"))
for ts in j.get("time_series", []): print("ts:", json.dumps(ts))
for f in j.get("files", []):
    if f.get("ftype") not in ("Image",): print("file", f.get("fid"), f.get("ftype"), f.get("fname"), f.get("ftag"), f.get("fdate"))
