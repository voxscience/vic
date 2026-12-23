"""Cross-match outbox TICs with the TESS eclipsing binary catalogue (Prsa et al. 2022, VizieR J/ApJS/258/16)."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import json, glob, requests, io, pandas as pd
tics = sorted({json.load(open(p))["tic"] for p in glob.glob(vpath("outbox/*/manifest.json"))})
q = 'select * from "J/ApJS/258/16/tess-ebs" where TIC in (' + ",".join(map(str, tics)) + ")"
r = requests.get("https://tapvizier.cds.unistra.fr/TAPVizieR/tap/sync",
                 params=dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", QUERY=q), timeout=180)
print(r.status_code); d = pd.read_csv(io.StringIO(r.text)) if r.status_code == 200 else None
print("TICs checked", len(tics), "| in TESS EB catalogue:", 0 if d is None else len(d))
if d is not None and len(d): print(d.to_string()[:3000])
else: print(r.text[:500])
