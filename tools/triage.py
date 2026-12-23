import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sqlite3, pandas as pd
c = sqlite3.connect(vpath("state/vic.db"))
d = pd.read_sql("""select s.tic, s.period, s.depth_ppm, s.snr, s.rp_re, s.ntr, t.known_toi, t.tmag, t.rad
                   from signals s join targets t using(tic) where s.verdict='CANDIDATE'""", c)
print("candidate signals", len(d), "on", d.tic.nunique(), "stars; stars searched",
      c.execute("select count(*) from targets where status='DONE'").fetchone()[0])
d["cls"] = pd.cut(d.rp_re, [0, 2, 4, 8, 15, 1e9], labels=["<2 Re (rocky?)", "2-4 Re (sub-Neptune)", "4-8 Re (Neptune)", "8-15 Re (giant)", ">15 Re (likely EB)"])
print(d.cls.value_counts().sort_index().to_string())
print("on stars already hosting a known TOI:", d.known_toi.notna().sum())
print("SNR>=50:", (d.snr >= 50).sum(), " SNR 9-15:", (d.snr < 15).sum())
print("deep enough for amateur follow-up (>=3000 ppm, Tmag<13):", ((d.depth_ppm >= 3000) & (d.tmag < 13)).sum())
