"""Decision 0083 stage 2b: CANDIDATE-rule loops by arithmetic on stored search outputs (tools/rule_bench.py records: every signal's
red-noise SNR, SDE, fill, flags and LEO-Vetter false-alarm tests). A copy is a false alarm if any signal would be CANDIDATE; a planet
or injection is recovered if the signal at its true period would be CANDIDATE. Flags are as recorded (not varied here).
Selection (fixed before results, decision 0083): maximise recovered planets + injections on the training folds subject to the
one-sided 95% upper bound on scrambled-copy false alarms <= 4.1 per 1,000 (A5 baseline); estimate on held-out folds.
  python tools/rule_loops.py OUT_DIR NULL_GLOB PLANET_GLOB[,GLOB2] INJECT_GLOB"""
import sys, os, json, glob, itertools, hashlib, pathlib as _p
from scipy.stats import beta, chi2

A5 = 4.1 / 1000


def poisson_upper(k, n): return float(chi2.ppf(0.95, 2 * (k + 1)) / 2) / n


def rows(pat): return [json.loads(l) for g in pat.split(",") for f in sorted(glob.glob(g)) for l in open(f)]


def variants():
    V = []
    for pink, sde, alone in itertools.product((9.0, 10.0, 10.5, 11.0, 12.0), (6.0, 7.0, 8.0, 9.0), (20.0, 30.0, 50.0)):
        V.append((f"SDE: pink>{pink} & SDE>={sde} | pink>{alone}", lambda s, pink=pink, sde=sde, alone=alone:
                  s["snr_pink"] > alone or (s["snr_pink"] > pink and s["sde"] >= sde)))
    FA = ("FA:invalid_transits", "FA:unphysical_duration", "FA:single_event", "FA:non_unique", "FA:data_gapped", "FA:chases",
          "FA:sinusoidal", "FA:bad_fit", "FA:chi", "FA:dmm", "FA:asymmetric")
    for pink, alone in itertools.product(tuple(float(x) for x in os.environ.get("RL_LEO_PINKS", "10.5,11,12,13.5").split(",")), (20.0, 30.0, 50.0)):
        for drop in (None,) + FA:
            use = set(FA) - {drop}
            V.append((f"LEO: pink>{pink} & no FA{'' if drop is None else ' except ' + drop[3:]} | pink>{alone}",
                      lambda s, pink=pink, alone=alone, use=use: s["snr_pink"] > alone or
                      (s["snr_pink"] > pink and "leo_fa" in s and not any(f in use or f.startswith("error") for f in s["leo_fa"]))))
    return V


def cand(s, fn): return s.get("fill", 0) <= 0.15 and not s.get("flags") and fn(s)


def hit(rec, fn):
    P = (rec.get("truth") or {}).get("period")
    for s in rec.get("signals", []):
        if P and abs(s["period"] / P - 1) < 0.003 and cand(s, fn): return True
    return False


def fold(key): return int(hashlib.sha256(f"fold:{key.split(':')[0]}".encode()).hexdigest(), 16) % 5


def main():
    out = _p.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    N = [r for r in rows(sys.argv[2]) if "error" not in r]; PL = [r for r in rows(sys.argv[3]) if "error" not in r and r.get("truth")]
    IJ = [r for r in rows(sys.argv[4]) if "error" not in r and r.get("truth")]
    V = variants(); log = open(out / "loops.jsonl", "w"); n = 0; held = []
    for k in range(5):
        tr = lambda R: [r for r in R if fold(r["key"]) != k]; te = lambda R: [r for r in R if fold(r["key"]) == k]
        best = None
        for name, fn in V:
            fa = sum(any(cand(s, fn) for s in r["signals"]) for r in tr(N)); nn = len(tr(N))
            rec = sum(hit(r, fn) for r in tr(PL)) + sum(hit(r, fn) for r in tr(IJ)); nr = len(tr(PL)) + len(tr(IJ))
            ok = poisson_upper(fa, nn) <= A5
            log.write(json.dumps(dict(loop=n, fold=k, variant=name, train_null=[fa, nn], train_recovered=[rec, nr], admissible=ok)) + "\n"); n += 1
            if ok and (best is None or rec > best[1]): best = (name, rec, fn)
        if best:
            fa = sum(any(cand(s, best[2]) for s in r["signals"]) for r in te(N)); rp = sum(hit(r, best[2]) for r in te(PL)); ri = sum(hit(r, best[2]) for r in te(IJ))
            held.append(dict(fold=k, variant=best[0], null=[fa, len(te(N))], planets=[rp, len(te(PL))], inject=[ri, len(te(IJ))]))
    full = {}
    for name, fn in V:
        if name in [h["variant"] for h in held] or name in ("SDE: pink>10.5 & SDE>=8.0 | pink>30.0", "LEO: pink>10.5 & no FA | pink>30.0"):
            fa = sum(any(cand(s, fn) for s in r["signals"]) for r in N)
            full[name] = dict(null=[fa, len(N)], null_upper_per_1000=round(1000 * poisson_upper(fa, len(N)), 2),
                              planets=[sum(hit(r, fn) for r in PL), len(PL)], inject=[sum(hit(r, fn) for r in IJ), len(IJ)])
    S = dict(loops=n, heldout=held, cv_null=[sum(h["null"][0] for h in held), sum(h["null"][1] for h in held)],
             cv_planets=[sum(h["planets"][0] for h in held), sum(h["planets"][1] for h in held)],
             cv_inject=[sum(h["inject"][0] for h in held), sum(h["inject"][1] for h in held)], full=full)
    (out / "summary.json").write_text(json.dumps(S, indent=1)); print(json.dumps(S, indent=1))


if __name__ == "__main__":
    main()
