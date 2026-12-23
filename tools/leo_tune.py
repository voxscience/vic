"""Phase 1 (c), decision 0017: tune the LEO-Vetter false-alarm thresholds on our own injections and scrambles. Changes no verdicts.

  python tools/leo_tune.py [--seed 1] [--db state/gate/<trial campaign>.db]

Objective (Kunimoto et al.): sqrt((1 - C)^2 + (1 - R)^2), minimised with scipy differential_evolution.
 C = share of injected planets that the search found at the right period (expected SNR >= 9) and the tests accept;
 R = share of scrambled TCEs that the tests reject.
Stars are split into two halves by their TIC id (hash), so no star is in both. The thresholds come from one half and every number
quoted comes from the other. The astrophysical tests are fixed: Rp > 22 Re, V = Rp/R* + b >= 1.5, significant secondary (a
planet-like one is exempt: depth < 10% of the primary, albedo < 1), odd-even above 3 sigma.
Results are marked PRELIMINARY below MIN_SCR scrambled TCEs or MIN_INJ injections per half."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import hashlib, json, math, sys, time, warnings, numpy as np
from vic.config import STATE
from vic.db import connect
from vic.leo import FA, FP
from vic import numbers as N
warnings.filterwarnings("ignore")
MIN_SCR, MIN_INJ = 300, 300
KEEP = ("too-few-transits", "centroid", "variable-star", "too-large(EB?)", "repeat-of-earlier-signal")      # Vic flags without a LEO equivalent
BOX = dict(MES=(5, 12), SHP=(0.3, 0.9), MS1=(-2, 4), MS2=(-2, 4), MS3=(-2, 4), chases=(0.3, 1.0), DMM=(1.05, 3), max_SES_to_MES=(0.5, 1.0),
           AIC1=(-200, 0), AIC2=(-200, 0), SWEET=(5, 50), ASYM=(3, 20), CHI=(4, 12), frac_gap=(0.2, 1.0))

def load(c):
    rows = []
    q = ("SELECT t.tic, t.source, t.verdict, t.flags, t.period, t.snr, t.snr_pink, i.exp_snr, l.metrics FROM leo_metrics l JOIN tces t ON t.id=l.tce_id "
         "LEFT JOIN injections i ON i.id=t.injection_id WHERE l.error IS NULL AND ((t.source='inject' AND t.is_injection=1 AND i.exp_snr>=9) OR t.source IN ('scramble','invert'))")
    for tic, src, v, fl, P, snr, pink, es, m in c.execute(q):
        rows.append(dict(tic=tic, src=src, verdict=v, flags=fl or "", P=P, snr=snr, pink=pink, exp=es, m=json.loads(m), half=hashlib.md5(f"leo:{tic}".encode()).digest()[0] % 2))
    return rows

def table(rows):
    keys = sorted({k for r in rows for k in r["m"]}); return {k: np.array([np.nan if r["m"].get(k) is None else r["m"][k] for r in rows], float) for k in keys}

def reject(M, th, names):
    from leo_vetter import thresholds as T
    bad = np.zeros(len(next(iter(M.values()))), bool)
    for n in names: bad |= np.asarray(getattr(T, n)(M, th)[0], bool)
    return bad

def score(M, inj, scr, th):
    b = reject(M, th, FA); C = 1 - b[inj].mean() if inj.any() else np.nan; R = b[scr].mean() if scr.any() else np.nan
    return C, R, math.hypot(1 - C, 1 - R)

def main():
    from scipy.optimize import differential_evolution
    from leo_vetter import thresholds as T
    seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 1
    c = connect(sys.argv[sys.argv.index("--db") + 1] if "--db" in sys.argv else None); rows = load(c); base = dict(T._default_thresholds); M = table(rows) if rows else {}
    inj = np.array([r["src"] == "inject" for r in rows], bool); scr = np.array([r["src"] == "scramble" for r in rows], bool); half = np.array([r["half"] for r in rows])
    cnt = {h: (int((inj & (half == h)).sum()), int((scr & (half == h)).sum())) for h in (0, 1)}
    if min(min(v) for v in cnt.values()) < 10: sys.exit(f"too few TCEs with LEO metrics to tune: injections, scrambles per half {cnt}")
    prelim = min(v[0] for v in cnt.values()) < MIN_INJ or min(v[1] for v in cnt.values()) < MIN_SCR
    tr = half == 0; keys = list(BOX); Mt = {k: v[tr] for k, v in M.items()}; mk = lambda x: {**base, **dict(zip(keys, map(float, x)))}
    r = differential_evolution(lambda x: score(Mt, inj[tr], scr[tr], mk(x))[2], list(BOX.values()), seed=seed, maxiter=300, popsize=12, tol=1e-6, polish=False)
    best = mk(r.x); te = ~tr; Mv = {k: v[te] for k, v in M.items()}; out = {}
    vic = np.array([r_["verdict"] != "CANDIDATE" for r_ in rows])
    n_scr = {h: len([1 for (t,) in c.execute("SELECT tic FROM truth_copies WHERE method='scramble'") if hashlib.md5(f"leo:{t}".encode()).digest()[0] % 2 == h]) for h in (1,)}[1]
    own = np.array([any(k in r_["flags"].split(",") for k in KEEP) for r_ in rows])
    for name, bad in (("Vic flags and CANDIDATE gate (now)", vic[te]), ("LEO defaults, FA + FP tests", reject(Mv, base, FA + FP)), ("LEO tuned, FA + FP tests", reject(Mv, best, FA + FP)),
                      ("LEO tuned + the Vic flags it does not replace", reject(Mv, best, FA + FP) | own[te])):
        i, s = inj[te], scr[te]; k = int((~bad[i]).sum()); e = int((~bad[s]).sum()); lo, hi = N.poisson(e)
        out[name] = dict(C=N.wilson(k, int(i.sum())), injections=int(i.sum()), escapes=e, scrambled_tces=int(s.sum()), copies=n_scr, per_1000=[1000 * x / max(n_scr, 1) for x in (e, lo, hi)])
    lost = {n: int((reject(Mv, best, [n]) & inj[te]).sum()) for n in FA + FP}
    res = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), preliminary=prelim, counts=cnt, tuned={k: best[k] for k in keys}, default={k: base[k] for k in keys}, train=score(Mt, inj[tr], scr[tr], best), held_out=out, planets_rejected_by=lost)
    (STATE / "truth" / "leo_tuned.json").write_text(json.dumps(res, indent=1, default=float))
    md = [f"# LEO-Vetter thresholds, {res['utc']}", "", ("PRELIMINARY: " if prelim else "") + f"training half {cnt[0][0]} injections and {cnt[0][1]} scrambled TCEs; held-out half {cnt[1][0]} and {cnt[1][1]}. Goal per half: {MIN_INJ} and {MIN_SCR}.", "",
          "Held-out half:", "", "| tests | C of found planets (1 sigma) | escapes | per 1,000 scrambled copies (1 sigma) |", "|---|---|---|---|"]
    md += [f"| {n} | {N.f(v['C'][0])} ({N.f(v['C'][1])}-{N.f(v['C'][2])}) of {v['injections']} | {v['escapes']} of {v['scrambled_tces']} | {N.f(v['per_1000'][0])} ({N.f(v['per_1000'][1])}-{N.f(v['per_1000'][2])}) |" for n, v in out.items()]
    md += ["", "| threshold | default | tuned |", "|---|---|---|", *[f"| {k} | {base[k]:g} | {best[k]:.3g} |" for k in keys], "", "Planets rejected in the held-out half, by test: " + (", ".join(f"{k} {v}" for k, v in lost.items() if v) or "none") + "."]
    (STATE / "truth" / "LEO_TUNED.md").write_text("\n".join(md) + "\n"); print("\n".join(md))

if __name__ == "__main__":
    main()
