"""Health probes. Each returns (ok, value, detail); ok=None means 'could not tell' and never triggers an action."""
import subprocess, sys, time, requests
from ..config import DB
from . import backup
from .platform import OPS, disk_free, memory, ram_floor

SMOKE = r"""
import sys, time, numpy as np, cupy as cp
from vic.bls_gpu import search, sde
t = np.arange(0, 20, 10 / 1440); r = np.random.default_rng(1).normal(0, 2e-4, len(t)); r[np.abs((t - 1) % 3.0) < 0.06] -= 2e-3
o = search(t, r - r.mean(), np.full(len(t), 1 / 2e-4**2), 1.0, 0.5, 10, 2); s, z = sde(o["power"])
p = 1 / o["freq"][int(np.argmax(s))]
if abs(p / 3 - 1) > 0.01: print(f"wrong answer: period {p}"); sys.exit(3)
f, tot = cp.cuda.runtime.memGetInfo(); print(f"{f / 2**20:.0f} of {tot / 2**20:.0f} MiB free")
"""

def gpu(timeout=120):
    """Runs the real search kernel on a synthetic transit in a fresh process and checks the answer."""
    t = time.time()
    try: r = subprocess.run([sys.executable, "-W", "ignore", "-c", SMOKE], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired: return False, None, f"smoke kernel did not finish in {timeout} s"
    last = (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
    return r.returncode == 0, round(time.time() - t, 2), last[0][:300]

def disk():
    g = disk_free() / 2**30; return g > OPS["floors"]["disk_gib"], round(g, 1), "GiB free"

def ram():
    a, tot = memory(); return a > ram_floor(), round(a / 2**30, 2), f"GiB available of {tot / 2**30:.1f}; floor {ram_floor() / 2**30:.1f}"

SITES = {"mast": ("https://archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_1_lc.sh",
                  "https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:TESS/product/tess2018206045859-s0001-0000000278660115-0120-s_lc.fits"),
         "exofop": ("https://exofop.ipac.caltech.edu/tess/",), "gaia": ("https://gea.esac.esa.int/tap-server/tap/availability",)}

def site(name):
    """First bytes of a real file: a login page or an error page does not count as reachable."""
    t = time.time()
    for url in SITES[name]:
        try:
            with requests.get(url, timeout=30, stream=True, headers={"User-Agent": "vic-pipeline/1.0 (+https://github.com/voxscience/vic)", "Range": "bytes=0-2879"}) as r:
                head = next(r.iter_content(2880), b"")
            if r.status_code not in (200, 206) or (url.endswith(".fits") and head[:6] != b"SIMPLE"):
                return False, None, f"HTTP {r.status_code} from {url.split('/')[2]}"
        except requests.RequestException as e:
            return False, None, f"{type(e).__name__} from {url.split('/')[2]}"
    return True, round(time.time() - t, 2), "s"

def integrity():
    t = time.time(); ok, msg = backup.check(DB, full=True); return ok, round(time.time() - t, 1), msg

def throughput(c):
    n = c.execute("SELECT COUNT(*) FROM results WHERE utc > strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-1 hour')").fetchone()[0]
    return n >= OPS["floors"]["stars_per_hour"], n, "stars in the last hour"

def hunt_rate(c):
    """Stars per hour the queue must be able to feed: the last 24 h, never less than the configured floor."""
    n = c.execute("SELECT COUNT(*) FROM results WHERE utc > strftime('%Y-%m-%dT%H:%M:%SZ','now','-24 hours')").fetchone()[0]
    return max(n / 24, OPS["feeder"]["min_stars_per_hour"])

def queue_depth(c):
    n = c.execute("SELECT COUNT(*) FROM targets WHERE status='QUEUED'").fetchone()[0]
    need = max(OPS["floors"]["queue_min"], OPS["floors"]["queue_hours"] * hunt_rate(c))
    return n >= need, n, f"stars queued; {need:.0f} needed for {OPS['floors']['queue_hours']} h"

def errors(c, window=3600):
    """Worst exception class of the last hour: (ok, share of stars, 'class (count)')."""
    t = time.time() - window
    r = c.execute("SELECT error_class, COUNT(*) n FROM star_errors WHERE utc > ? GROUP BY error_class ORDER BY n DESC LIMIT 1", (t,)).fetchone()
    if not r: return True, 0.0, "no errors"
    done = c.execute("SELECT COUNT(*) FROM results WHERE utc > ?", (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t)),)).fetchone()[0]
    share = r[1] / max(done + r[1], 1)
    return r[1] < 20 or share < OPS["floors"]["error_rate"], round(share, 4), f"{r[0]} ({r[1]})"
