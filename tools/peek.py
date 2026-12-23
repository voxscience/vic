import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sqlite3, pandas as pd, shutil
pd.set_option("display.width", 250)
c = sqlite3.connect(vpath("state/vic.db"))
print(c.execute("select status,count(*) from targets group by status").fetchall())
print(c.execute("select verdict,count(*) from signals group by verdict").fetchall())
print(c.execute("select min(utc),max(utc),count(*),round(avg(seconds),2),sum(note like '%ffi=0%') from results").fetchall())
q = """select tic,kind,round(period,4) P,round(dur_h,2) dh,round(depth_ppm) dep,round(snr,1) snr,round(sde,1) sde,ntr,
       round(rp_re,1) rp,round(dur_ratio,2) dr,verdict,flags from signals where verdict in ('CANDIDATE','SINGLE') order by id"""
print(pd.read_sql(q, c).to_string())
print(pd.read_sql("select flags, count(*) n from signals where verdict='WEAK' group by flags order by n desc limit 12", c).to_string())
print("disk free GiB", round(shutil.disk_usage(vpath("")).free / 2**30, 1))
