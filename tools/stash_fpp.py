"""Copy TRICERATOPS outputs from the submission folders into the permanent candidate package folders."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sqlite3, shutil, pathlib
c = sqlite3.connect(vpath("state/vic.db"))
sub = pathlib.Path(vpath("submission_2026-12-13"))
for d in sub.glob("*_candidate"):
    tic = int(d.name.split("_")[1][3:])
    pkg = pathlib.Path(c.execute("select package from reviews where tic=? and package is not null", (tic,)).fetchone()[0])
    for p in d.glob("triceratops_*"):
        shutil.copy(p, pkg / p.name); print(tic, "->", pkg.name, p.name)
