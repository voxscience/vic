"""Run the second-pass review (vic.review.review_signal) on known planets the detector recovered in the
benchmark, exactly as if they were new candidates, and record which rules reject them.

The tested object is removed from the star's known list (so it is not masked or matched); other known objects on the
star are still masked, as in production. Known false positives are excluded. Output: state/review_bench.jsonl."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import ROOT as DATA
import json, sys, pathlib, threading, numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from vic.db import connect
from vic.known import load as load_known
from vic import review as R
from vic.analyze import stellar

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = DATA / "state" / (sys.argv[1] if len(sys.argv) > 1 else "review_bench.jsonl")

class Proxy:
    """DB connection that hides other pipeline signals on the star (benchmark stars were not hunted the same way)."""
    def __init__(self, c): self.c = c
    def execute(self, q, *a):
        if q.strip().lower().startswith("select period,t0,dur_h from signals"):
            class E:
                def fetchall(self): return []
            return E()
        return self.c.execute(q, *a)

known = load_known()
bench = [json.loads(l) for l in open(DATA / "state" / "benchmark.jsonl")]
objs = [b for b in bench if "obj" in b and b["found"] and "false positive" not in b["obj"]]
done = set()
if OUT.exists():
    done = {json.loads(l)["obj"] for l in open(OUT)}
lock = threading.Lock()

def one(b):
    if b["obj"] in done: return
    c = connect(); px = Proxy(c)
    row = c.execute("select tic from targets where tic=?", (b["tic"],)).fetchone()
    if not row:
        rec = dict(obj=b["obj"], tic=b["tic"], status="SKIP", reasons=["not in targets table"])
    else:
        ks = known.get(b["tic"], [])
        me = [k for k in ks if k["toi"] == b["obj"]]
        if not me:
            rec = dict(obj=b["obj"], tic=b["tic"], status="SKIP", reasons=["not in known list"])
        else:
            k = me[0]
            dur = float(k["dur_h"]) if np.isfinite(float(k["dur_h"])) else 3.0
            kn = {b["tic"]: [x for x in ks if x["toi"] != b["obj"] and R.__dict__ and True]}
            # drop other catalogue entries describing the same object (e.g. TOI-x.01 and its confirmed-planet name)
            from vic.known import alias
            kn[b["tic"]] = [x for x in kn[b["tic"]] if alias(b["P"], x["period"], tol=0.003) is None]
            sig = (-1, b["tic"], b["P"], float(k["epoch"]), dur, b["depth"], b.get("snr") or 0)
            try:
                with ThreadPoolExecutor(4) as pool:
                    status, score, reasons, fit, d = R.review_signal(px, sig, pool, kn)
                rad, teff = c.execute("select rad,teff from targets where tic=?", (b["tic"],)).fetchone()
                Rs, rho_cat, _ = stellar({}, dict(rad=rad, teff=teff))
                kk, P, T14 = fit["rp_rs"], fit["period"], fit["duration_h"] / 24
                aR0 = (1 + kk) / np.sin(np.pi * T14 / P)
                rho_max = 3 * np.pi / (6.674e-8 * (P * 86400) ** 2) * aR0 ** 3 / 1.41
                rec = dict(obj=b["obj"], tic=b["tic"], P=b["P"], depth=b["depth"], status=status, reasons=reasons,
                           depth_snr=fit["depth_snr"], flat_fraction=fit["flat_fraction"], rho_ratio=fit["rho_ratio"],
                           rho_max_ratio=rho_max / rho_cat if rho_cat > 0 else None, n_blends=len(fit["gaia_blends"]),
                           sector_p=fit["sector_consistency_p"], rp_re=fit["rp_re"], gaia_pending=fit.get("gaia_pending") or [])
            except Exception as e:
                rec = dict(obj=b["obj"], tic=b["tic"], status="ERROR", reasons=[repr(e)[:200]])
    with lock:
        with open(OUT, "a") as fh: fh.write(json.dumps(rec, default=float) + "\n")
        print(rec["obj"], rec["status"], "; ".join(rec["reasons"])[:160], flush=True)

with ThreadPoolExecutor(10) as ex:      # network-bound (MAST, Gaia); 6 before decision 0056
    list(ex.map(one, objs))
print("DONE", flush=True)
