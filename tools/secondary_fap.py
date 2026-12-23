"""Per-star false-alarm probability of the secondary-eclipse statistic (decision 0053, evidence criterion S5).

  python tools/secondary_fap.py TIC PERIOD [N]

The S2 statistic (vic/vet.py) is the deepest box dip of the transit duration found among 41 trial phases between
0.25 and 0.75: a maximum over many trials, so pure noise gives about 2 sigma and passes 3 sigma about 5% of the time, and
correlated noise on the star raises it further. This tool asks how unusual the observed value is for this star:

  observed S = the S2 statistic at the candidate's period and epoch, primary transits masked;
  null S'   = the same statistic on the same light curve folded at N wrong periods (P x (1 + u), |u| in 2%-25%, away from
              simple ratios), where a real secondary eclipse is smeared out but the star's noise, gaps and cadence are kept;
  FAP       = (1 + #{S' >= S}) / (N + 1).

A small FAP means the secondary dip is deeper than this star's noise makes by chance: a sign of an eclipsing binary.
Output: state/secondary/TIC<tic>_P<period>.json."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import ROOT as DATA
import sys, json, os, numpy as np
from concurrent.futures import ThreadPoolExecutor
from vic.db import connect, now
from vic.provenance import Run
from vic.fetch import download_star, plan
from vic.known import load as load_known
from vic.analyze import analyze, prepare
from vic.vet import box_fit, mask

PHASES = np.linspace(0.25, 0.75, 41)          # exactly the S2 grid in vet.py

def stat(t, r, w, P, t0, D):
    best = 0.0
    for ph in PHASES:
        s = box_fit(t, r, w, P, t0 + ph * P, D)
        if s["depth"] > 0 and s["err"] > 0 and s["depth"] / s["err"] > best: best = s["depth"] / s["err"]
    return float(best)

def wrong_periods(P, n, seed):
    rng = np.random.default_rng(seed); out = []
    while len(out) < n:
        u = rng.uniform(0.02, 0.25) * rng.choice([-1, 1]); q = P * (1 + u)
        if min(abs(q / P - x) for x in (0.5, 2 / 3, 0.75, 1.25, 4 / 3, 1.5, 2.0)) > 0.01: out.append(q)
    return out

def run_lc(L, P, t0, D, n, seed):
    t, r, w = L["t"], L["r"], 1 / L["sig"] ** 2
    m = mask(dict(L), P, t0, D, f=1.5)            # primary transits out, so wrong periods never fold them into the window
    tm, rm, wm = m["t"], m["r"], 1 / m["sig"] ** 2
    s_raw = stat(t, r, w, P, t0, D)               # as S2 (no mask): sanity check against the stored value
    s_obs = stat(tm, rm, wm, P, t0, D)
    nulls = [stat(tm, rm, wm, q, t0, D) for q in wrong_periods(P, n, seed)]
    k = sum(1 for x in nulls if x >= s_obs)
    return dict(s2_recomputed=s_raw, s_obs=s_obs, n_null=n, n_exceed=k, fap=(1 + k) / (n + 1),
                null_median=float(np.median(nulls)), null_p95=float(np.percentile(nulls, 95)), null_max=float(max(nulls)))

def main():
    tic, period = int(sys.argv[1]), float(sys.argv[2]); n = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
    out = _p.Path(os.environ.get("SEC_OUT") or (DATA / "state" / "secondary")); out.mkdir(parents=True, exist_ok=True)
    with Run("secondary_fap", note=f"TIC {tic} P={period}") as run, ThreadPoolExecutor(12) as pool:
        c = connect()
        r = c.execute("SELECT tic,priority,nsec,tmag,teff,rad,known_toi,ra,dec,sectors FROM targets WHERE tic=?", (tic,)).fetchone()
        row = dict(zip(("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors"), r))
        lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
        kn = load_known().get(tic, [])
        if os.environ.get("SEC_TARGET_KNOWN"):    # calibration on catalogued objects: keep masking the others, not the target
            from vic.known import alias
            kn = [k for k in kn if alias(period, k["period"], tol=0.01) is None]
        _, sigs, _ = analyze(tic, prepare(lc, row), lc["meta"], row, kn, keep_work=True)
        hit = [s for s in sigs if s.get("kind") == "periodic" and s.get("period") and abs(s["period"] / period - 1) < 0.003]
        if not hit: raise SystemExit(f"signal at P={period} not found in the real light curve")
        s = hit[0]; W = s["_work"]; L = W.get("native") or W
        P, t0, D = s["period"], s["t0"] - 2457000.0, s["dur_h"] / 24
        res = run_lc(L, P, t0, D, n, seed=tic % (2 ** 31))
        res.update(tic=tic, period=P, t0_btjd=t0, dur_h=s["dur_h"], s2_pipeline=s.get("secondary_sig"), utc=now(),
                   method="decision 0053: deepest dip at 41 phases 0.25-0.75 vs the same statistic at wrong periods")
        json.dump(res, open(out / f"TIC{tic}_P{period:.4f}.json", "w"), indent=1)
        run.log("secondary_fap", **{k: res[k] for k in ("s_obs", "fap", "n_exceed")})
        print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()}))

if __name__ == "__main__":
    main()
