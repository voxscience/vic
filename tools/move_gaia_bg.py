import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sqlite3, shutil, pathlib, subprocess
root = pathlib.Path(vpath("")); c = sqlite3.connect(root / "state" / "vic.db")
for p in root.glob("*_gaia_background.csv"):
    tic = int(p.name.split("_")[0])
    pkg = pathlib.Path(c.execute("select package from reviews where tic=? and package is not null", (tic,)).fetchone()[0])
    shutil.copy(p, pkg / "triceratops_gaia_background.csv")
    subprocess.run(["git", "-C", str(root), "rm", "-q", "--cached", p.name])
    dst = root / "state" / "triceratops"; dst.mkdir(exist_ok=True); shutil.move(str(p), dst / p.name)
    print(tic, "->", pkg.name)
open(root / ".gitignore", "a").write("/*.csv\n.uv-python/\n.uv-cache/\n")
