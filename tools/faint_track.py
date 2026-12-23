"""Decision 0031: are TGLC light curves (Han & Brandt 2023, MAST) better than the TESS-SPOC ones for stars fainter than Tmag 13.5?
Same stars, same 30-minute sectors, same injected planets; plus inverted and scrambled copies. Trial data root only; writes no signals.

  VIC_ROOT=<trial root> python tools/faint_track.py [stars=60]      -> state/faint/track_ffi.jsonl (resumable)"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import hashlib, io, json, sys, numpy as np
from astropy.io import fits
from concurrent.futures import ThreadPoolExecutor
from vic import analyze as A, config, truth, sample
from vic.config import ROOT, STATE, TRUTH
from vic.db import connect
from vic.fetch import plan, download_star, _get
from vic.known import load
LAST = 11            # newest TGLC sector at MAST on 2026-12-15

def tglc(gaia, ra, dec, pool):
    """Light curve in the format of fetch.download_star from the aperture flux, or None."""
    from astroquery.mast import Observations as O
    o = O.query_criteria(provenance_name="TGLC", coordinates=f"{ra} {dec}", radius="0.003 deg"); files = {}
    for r in o:
        if f"gaiaid-{gaia}-" in str(r["obs_id"]): files[int(r["sequence_number"])] = str(r["dataURL"])
    P = []
    for s, b in pool.map(lambda x: (x[0], _get(x[1], True)), sorted(files.items())):
        if b is None: continue
        with fits.open(io.BytesIO(b), memmap=False) as h:
            d = h[1].data; t, f = np.asarray(d["time"], float), np.asarray(d["cal_aper_flux"], float); q = (np.asarray(d["TESS_flags"]) == 0) & (np.asarray(d["TGLC_flags"]) == 0)
        ok = q & np.isfinite(t) & np.isfinite(f) & (f > 0)
        if ok.sum() < 100: continue
        t, f = t[ok], f[ok] / np.median(f[ok]); n = 1.4826 * np.median(np.abs(np.diff(f) - np.median(np.diff(f)))) / 2 ** 0.5
        P.append(dict(t=t, f=f, e=np.full(len(t), max(n, 1e-6)), cx=np.zeros(len(t)), cy=np.zeros(len(t)), sector=np.full(len(t), s, np.int16)))
    if not P: return None
    out = {k: np.concatenate([p[k] for p in P]) for k in P[0]}; i = np.argsort(out["t"]); return dict({k: v[i] for k, v in out.items()}, meta={}, camccd={}, n2min=0, nffi=len(P))

def only(lc, secs):
    m = np.isin(lc["sector"], secs); return {k: (v[m] if isinstance(v, np.ndarray) and len(v) == len(m) else v) for k, v in lc.items()}

def main():
    if str(ROOT) == "/var/lib/vic": sys.exit("use a trial data root, not the live one")
    config.SWITCHES.update(cadence_count=True, transit_safe_filter=True)      # without them no 30-min light curve can pass (decision 0032)
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 60; c = connect(); known = load(); pool = ThreadPoolExecutor(8); out = STATE / "faint" / "track_ffi.jsonl"; out.parent.mkdir(exist_ok=True)
    R = [json.loads(l) for l in open(out)] if out.exists() else []; done = {r["tic"] for r in R}; TRUTH.update(rp_min_re=3.0, rp_max_re=14.0, p_min_d=0.6, p_max_d=12.0)      # what one or two sectors of a faint star can show
    S = sorted(c.execute("SELECT t.tic, t.ra, t.dec, t.sectors, t.tmag, t.rad, t.teff FROM targets t JOIN results r ON r.tic=t.tic WHERE t.tmag BETWEEN 13.5 AND 16 AND t.dec<-10 AND t.rad BETWEEN 0.1 AND 1.5").fetchall(), key=lambda r: hashlib.sha256(f"faint:{r[0]}".encode()).hexdigest())
    for tic, ra, dec, secs, tmag, rad, teff in S:
        if len([r for r in R if "tglc" in r]) >= n: break
        if tic in done: continue
        r = dict(tic=tic, tmag=tmag, rad=rad)
        try:
            pl = [p for p in plan(tic, ra, dec, secs) if p[0] <= LAST and p[1] == "ffi"];  sp = download_star(tic, pl, pool) if pl else None
            if sp is not None:
                g = sample._tic([tic]); g = str(g.GAIA.iloc[0]).strip(); tg = tglc(g, ra, dec, pool) if g.isdigit() else None
                both = sorted(set(np.unique(sp["sector"])) & set(np.unique(tg["sector"]))) if tg else []
                if both:
                    row = dict(rad=rad, teff=teff or 4000); K = known.get(tic, []); r["sectors"] = [int(s) for s in both]
                    for name, lc in (("spoc", only(sp, both)), ("tglc", only(tg, both))):
                        lc = truth.mask_known_raw(lc, K); go = lambda l: A.analyze(tic, A.prepare(l, row), {}, row, []); x = {"cdpp": go(lc)[0]["cdpp_ppm"], "kept": 0, "found": 0, "n": 0, "false": 0}
                        for k in range(4):
                            real = truth._rng; truth._rng = lambda t, m, j=0, k=k: real(t, m, 100 + k)
                            try: l, p = truth.inject(lc, rad, row["teff"], tic)
                            finally: truth._rng = real
                            m = truth.match(p, go(l)[1]); x["n"] += 1; x["found"] += m["recovered"]; x["kept"] += m["rec_verdict"] == "CANDIDATE"
                        x["false"] = sum(s["verdict"] == "CANDIDATE" for l in (truth.invert(lc), truth.scramble(lc, tic)) if l is not None for s in go(l)[1]); r[name] = x
        except Exception as e: print(tic, "skipped:", repr(e)[:120], flush=True); continue
        R.append(r); open(out, "a").write(json.dumps(r) + "\n")
        if "tglc" in r: print(r, flush=True)
    J = [r for r in R if "tglc" in r]; s = lambda a, k: sum(r[a][k] for r in J); print("stars", len(J), "of", len(R), "tried | median TGLC / SPOC noise", round(float(np.median([r["tglc"]["cdpp"] / r["spoc"]["cdpp"] for r in J])), 2) if J else None)
    for a in ("spoc", "tglc"): print(a, "injected", s(a, "n"), "found", s(a, "found"), "kept", s(a, "kept"), "false", s(a, "false"))

if __name__ == "__main__":
    main()
