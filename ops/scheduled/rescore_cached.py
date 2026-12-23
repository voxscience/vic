"""Runs the live release's tools/evidence_standard.py with the eclipsing-binary catalogue look-ups (VizieR, Villanova per-star
pages) answered from a disk cache up to 1 hour old, so the 5-minute dashboard refresh does not hit those sites every 5 minutes.
Only successful (HTTP 200) answers are cached; the hourly run (run-hourly.sh) calls the sites directly and refreshes the cache."""
import sys, os, time, json, hashlib, pathlib, runpy, requests
CACHE = pathlib.Path("/var/lib/vic/state/eb_http_cache"); CACHE.mkdir(exist_ok=True); TTL = 3600
HOSTS = ("tessebs.villanova.edu", "tapvizier.cds.unistra.fr", "vizier.cfa.harvard.edu")
_get = requests.get
class R:  # minimal stand-in for a cached requests.Response
    def __init__(self, status, text): self.status_code, self.text = status, text
def get(url, *a, **k):
    if not any(h in url for h in HOSTS): return _get(url, *a, **k)
    f = CACHE / (hashlib.sha256(json.dumps([url, k.get("params")], sort_keys=True, default=str).encode()).hexdigest() + ".json")
    if f.exists() and time.time() - f.stat().st_mtime < TTL:
        d = json.load(open(f)); return R(d["status"], d["text"])
    r = _get(url, *a, **k)
    if r.status_code == 200:
        tmp = f.with_suffix(".tmp"); json.dump({"status": 200, "text": r.text}, open(tmp, "w")); os.replace(tmp, f)
    return r
requests.get = get
tool = "/opt/vic/current/tools/evidence_standard.py"; sys.argv = [tool]; sys.path.insert(0, "/opt/vic/current")
runpy.run_path(tool, run_name="__main__")
