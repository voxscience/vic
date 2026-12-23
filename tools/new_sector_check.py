"""Exit code 10 if MAST has light curves for a TESS sector newer than the ones in state/sectors.json, else 0.
Used by run_forever.ps1 every 6 hours so new sectors are searched within hours of release."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import json, sys, pathlib, requests
STATE = pathlib.Path(vpath("state"))
have = max(int(k) for k in json.load(open(STATE / "sectors.json")))
nxt = have + 1
for kind in ("lc",):
    r = requests.head(f"https://archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_{nxt}_{kind}.sh", timeout=60)
    if r.status_code == 200:
        print(f"new sector {nxt} available"); sys.exit(10)
r = requests.head(f"https://archive.stsci.edu/hlsps/tess-spoc/s{nxt:04d}/", timeout=60)
if r.status_code == 200:
    print(f"new TESS-SPOC FFI sector {nxt} available"); sys.exit(10)
print(f"no sector newer than {have}"); sys.exit(0)
