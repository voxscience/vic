import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import pandas as pd, sqlite3, json
k = pd.read_csv(vpath("state/known.csv")); c = sqlite3.connect(vpath("state/vic.db"))
for tic, fit in c.execute("select tic, fit from reviews where status='SHORTLIST'"):
    f = json.loads(fit)
    for r in k[k.tic == tic].itertuples():
        if pd.isna(r.epoch):
            print(tic, r.label, "no epoch"); continue
        n = (r.epoch - f["epoch_bjd"]) / f["period"]; off = (n - round(n)) * f["period"] * 24
        print(tic, r.label, "known P", r.period, "-> our P", round(f["period"], 5), "cycles", round(n, 3), "offset h", round(off, 2))
