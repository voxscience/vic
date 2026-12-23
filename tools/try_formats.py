"""Dry run: write the standard-format data/ folder for one existing review package into state/scratch (not the outbox)."""
import sys, json, pathlib, sqlite3
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from vic.config import STATE
from vic.formats import package_tables
from vic.publish import predicted
from astropy.io import fits
tic = int(sys.argv[1])
c = sqlite3.connect(STATE / "vic.db", timeout=60)
fit, pkg = c.execute("SELECT fit, package FROM reviews WHERE tic=? AND package IS NOT NULL ORDER BY utc DESC", (tic,)).fetchone()
f = json.loads(fit); dest = STATE / "scratch" / f"TIC{tic}"; dest.mkdir(parents=True, exist_ok=True)
files = package_tables(dest, tic, f, pathlib.Path(pkg) / "in_transit_data.csv", predicted(f))
for p in files: print(p.name, p.stat().st_size, "bytes")
with fits.open(files[0], checksum=True) as h:
    h.verify("exception"); print(repr(h[1].header)[:900]); print(len(h[1].data), "rows")
print(open(files[2]).read()[:900])
