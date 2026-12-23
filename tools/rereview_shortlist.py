import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sqlite3, shutil, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
c = sqlite3.connect(vpath("state/vic.db"))
for (p,) in c.execute("select package from reviews where status='SHORTLIST' and package is not null").fetchall():
    shutil.rmtree(p, ignore_errors=True)
c.execute("delete from reviews where status='SHORTLIST'"); c.commit()
from vic.review import run
run()
print(c.execute("select status,count(*) from reviews group by status").fetchall())
