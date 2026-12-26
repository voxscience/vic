"""Decisions 0107 + 0108 applied offline to a population run (recorded signals, repeat_info, LEO tests); grades the v5.2 set.
  python tools/v52_eval.py RUN_ROOT --part dev|holdout|all [--no0108] [--no0107]
For each TOI the signal at the catalogue period gets a new verdict:
  0108 (i)  a 'mask residual' demotion stands only if some repeat is still evidence: a residual within min(0.25, 2.5 x earlier
            duration / P) of phase 0, or a second dip that 0087b does not exempt (two dips per orbit at P/2; albedo x (1 - 2/SNR) <= 1);
  0107      LEO-gated signals (8 < SNR <= 20, no flag, fill <= 0.15) pass unless a remaining test stops them (decision 0107);
  0108 (ii) FA:unphysical_duration stops a CANDIDATE at any SNR > 8.
Outputs: FP and CP/KP reaching CANDIDATE vs the run's own verdicts (McNemar), A2 under the new rule, and the loss ledger (A3, A4)."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parent))
import sys, json, glob, pathlib, collections
from pop_grade import mcnemar, ntr_map
from loss_ledger import up, lo

UD = "FA:unphysical_duration"


def still_evidence(s, sigs):
    for e in s.get("repeat_info") or []:
        P, Pr = s["period"], e["period"]; ph = e["phase"]
        n = min((0.5, 1, 2), key=lambda k: abs(Pr / P - k))
        tol = min(0.25, 2.5 * (s["dur_h"] / 24) / P)
        if n in (1, 2) and abs(ph) < tol: return True                       # residual under the Robovetter window: still demotes
        if n == 0.5 and min(abs(ph), abs(abs(ph) - 0.5)) > 0.05: continue   # 0087b (a): two dips per orbit
        later = next((x for x in sigs if abs(x["period"] / Pr - 1) < 1e-6), None)
        snr = (later or {}).get("snr") or 0; ag = e.get("albedo")
        if ag is None or snr <= 0: return True                              # check that did not run did not pass
        if ag * max(0.0, 1 - 2 / snr) > 1.0: return True                    # 0087b (b): no occultation explains it
    return False


def verdict(s, sigs, use07=True, use08=True):
    v = s["verdict"]; fa = [t for t in (s.get("leo_fa") or []) if t != "FA:chases"]; snr = s.get("snr_pink") or 0
    fl = s.get("flags") or []; fl = fl if isinstance(fl, list) else [x for x in str(fl).replace(";", ",").split(",") if x]
    demoted = bool(s.get("demoted_by"))
    if use08 and demoted and "mask residual" in s["demoted_by"] and not still_evidence(s, sigs):
        v, demoted = "CANDIDATE", False
    if use07 and v not in ("CANDIDATE", "KNOWN") and not fl and not demoted and (s.get("fill") or 0) <= 0.15 and 8 < snr <= 20:
        rest = [t for t in fa if t not in ("FA:invalid_transits", "FA:dmm") and (snr <= 14.0 or t == UD)]
        if not rest: v = "CANDIDATE"
    if use08 and v == "CANDIDATE" and snr > 8 and UD in fa: v = "WEAK"
    return v, demoted


def run(root, part, use07=True, use08=True):
    ntr = ntr_map(); rows = []
    for f in sorted(glob.glob(str(pathlib.Path(root) / "state/rulebench/planet_*.jsonl"))):
        for l in open(f):
            r = json.loads(l)
            if "error" in r or (part != "all" and r.get("part") != part): continue
            P = r["truth"]["period"]; s = next((s for s in r["signals"] if s.get("period") and abs(s["period"] / P - 1) < 0.01), None)
            if s is None: continue
            v, dem = verdict(s, r["signals"], use07, use08)
            rows.append(dict(toi=r["key"].split(":")[1], disp=r.get("disposition"), old=s["verdict"], new=v, snr=s.get("snr_pink") or 0,
                             ntr=ntr.get(r["key"].split(":")[1], 0) or 0, residual=dem and "mask residual" in (s.get("demoted_by") or ""),
                             flags=s.get("flags"), fa=s.get("leo_fa") or []))
    return rows


def report(rows, label):
    ok = lambda v: v in ("CANDIDATE", "KNOWN")
    print(label)
    for lab, d in (("FP", ("FP",)), ("CP/KP", ("CP", "KP"))):
        X = [x for x in rows if x["disp"] in d]; g = sum(ok(x["new"]) and not ok(x["old"]) for x in X); l_ = sum(ok(x["old"]) and not ok(x["new"]) for x in X)
        print(f"  {lab}: n={len(X)} CANDIDATE {sum(ok(x['old']) for x in X)} -> {sum(ok(x['new']) for x in X)} (gained {g}, lost {l_}); "
              f"p_rise {mcnemar(l_, g):.4f} p_fall {mcnemar(g, l_):.4f}")
        if lab == "CP/KP": print("    lost:", [(x["toi"], round(x["snr"], 1)) for x in X if ok(x["old"]) and not ok(x["new"])])
    C = [x for x in rows if x["disp"] in ("CP", "KP")]
    a2 = [x["toi"] for x in C if x["residual"] and not ok(x["new"])]
    print(f"  A2 (CP/KP demoted by a mask residual): {len(a2)} {a2}")
    def cause(x):
        if ok(x["new"]): return "kept"
        fl = x["flags"] or ""
        if fl: return "vet flag"
        if x["residual"] or "repeat" in str(fl): return "repeat"
        if x["snr"] <= 8: return "red SNR <= 8"
        if x["fa"]: return "LEO gate"
        return "no cause"
    c = collections.Counter(cause(x) for x in C); n = len(C); k = c["vet flag"] + c["repeat"] + c["LEO gate"]
    S = [x for x in C if x["snr"] >= 12 and x["ntr"] >= 3]
    print(f"  ledger: {dict(c)}; A4 {k}/{n} = {100 * k / max(n, 1):.2f}% (95% {lo(k, n):.2f}-{up(k, n):.2f}%); "
          f"A3 no-cause strong: {[x['toi'] for x in S if cause(x) == 'no cause']}")


if __name__ == "__main__":
    a = sys.argv; part = a[a.index("--part") + 1] if "--part" in a else "dev"
    report(run(a[1], part, "--no0107" not in a, "--no0108" not in a), f"[{pathlib.Path(a[1]).name} part={part} 0107={'--no0107' not in a} 0108={'--no0108' not in a}]")
