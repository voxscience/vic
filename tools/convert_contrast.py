"""Convert published ExoFOP sensitivity tables to TRICERATOPS input (separation_arcsec,delta_mag), values unchanged."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import pathlib, re
d = pathlib.Path(vpath("state/imaging"))
def speckle(src, dst):
    rows = [l.split() for l in open(d / src) if l.strip() and not l.startswith("#")]
    open(d / dst, "w").write("\n".join(f"{float(r[2])},{float(r[3])}" for r in rows if len(r) >= 4))
def palomar(src, dst):
    rows = []
    for l in open(d / src):
        m = re.match(r"\s*([0-9.]+),\s*([0-9.]+),\s*([0-9.]+)\s*$", l)
        if m and float(m.group(1)) > 0: rows.append(f"{float(m.group(1))},{float(m.group(2))}")
    open(d / dst, "w").write("\n".join(rows))
speckle("TOI7333I-sd20250806-832_sensitivity.dat", "cc_TIC160585062_Gemini_832nm.csv")
palomar("TOI7333I-dc20250705-Kcont_plot.tbl", "cc_TIC160585062_Palomar_K.csv")
palomar("TOI7357I-dc20250515-Kcont_plot.tbl", "cc_TIC270494650_Palomar_K.csv")
for f in sorted(d.glob("cc_*.csv")):
    t = open(f).read().splitlines(); print(f.name, len(t), "rows; first", t[0], "last", t[-1])
