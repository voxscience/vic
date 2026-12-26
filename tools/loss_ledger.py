"""One loss ledger for confirmed planets (L55): every CP/KP found at its catalogue period gets exactly one outcome, and A3, A4 are
read from the same ledger (decisions 0091, 0099, 0102; optional 0107 applied offline to the recorded LEO tests).

Outcome order (first that applies): kept (CANDIDATE/KNOWN) | vet flag (the flags, as recorded) | repeat demotion | fill > 0.15 |
red SNR <= 8 | LEO gate (the tests that stop it) | no cause.
A4 (0091 + 0102) = (vet flag + repeat + LEO gate) / found; A3 (0099) = strong (red SNR >= 12, >= 3 transits) with "no cause".

  python tools/loss_ledger.py RUN_ROOT [--part dev|holdout|all] [--rule 0085|0107] [--keys FILE]"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parent))
import sys, json, glob, pathlib, collections
from scipy.stats import beta
import pop_grade as G

up = lambda k, n: 100 * beta.ppf(0.95, k + 1, n - k) if n else float("nan")
lo = lambda k, n: 100 * beta.ppf(0.05, k, n - k + 1) if k else 0.0


def leo_stops(fa, snr, rule):
    fa = [t for t in fa if t != "FA:chases"]
    if rule == "0107":
        fa = [t for t in fa if t not in ("FA:invalid_transits", "FA:dmm") and (snr <= 14.0 or t == "FA:unphysical_duration")]
    return fa if 8 < snr <= 20 else []


def ledger(root, part="all", rule="0085", keys=None):
    ntr = G.ntr_map(); out = []
    for f in sorted(glob.glob(str(pathlib.Path(root) / "state/rulebench/planet_*.jsonl"))):
        for l in open(f):
            r = json.loads(l)
            if "error" in r or r.get("disposition") not in ("CP", "KP"): continue
            if part != "all" and r.get("part") != part: continue
            if keys is not None and r["key"] not in keys: continue
            P = r["truth"]["period"]; s = next((s for s in r["signals"] if s.get("period") and abs(s["period"] / P - 1) < 0.01), None)
            if s is None: continue
            toi = r["key"].split(":")[1]; snr = s.get("snr_pink") or 0; fl = s.get("flags") or []
            fl = fl if isinstance(fl, list) else [x for x in str(fl).replace(";", ",").split(",") if x]
            leo = leo_stops(s.get("leo_fa") or [], snr, rule)
            if rule == "0107" and s["verdict"] not in ("CANDIDATE", "KNOWN") and not fl and not s.get("demoted_by") \
                    and (s.get("fill") or 0) <= 0.15 and 8 < snr <= 20 and not leo:
                o = ("kept", "0107")
            elif s["verdict"] in ("CANDIDATE", "KNOWN"): o = ("kept", "")
            elif fl: o = ("vet flag", ",".join(fl))
            elif s.get("demoted_by"): o = ("repeat", "")
            elif (s.get("fill") or 0) > 0.15: o = ("fill", "")
            elif snr <= 8: o = ("red SNR <= 8", "")
            elif leo: o = ("LEO gate", ",".join(leo))
            else: o = ("no cause", s["verdict"])
            out.append(dict(toi=toi, snr=snr, ntr=ntr.get(toi, 0) or 0, outcome=o[0], detail=o[1]))
    return out


def report(L, label=""):
    n = len(L); c = collections.Counter(x["outcome"] for x in L)
    k4 = c["vet flag"] + c["repeat"] + c["LEO gate"]
    S = [x for x in L if x["snr"] >= 12 and x["ntr"] >= 3]; a3 = [x for x in S if x["outcome"] == "no cause"]
    L3 = [x for x in L if x["ntr"] >= 3]; k43 = sum(x["outcome"] in ("vet flag", "repeat", "LEO gate") for x in L3)
    print(f"{label} found {n}: " + ", ".join(f"{k} {v}" for k, v in c.most_common()))
    print(f"  A4 (0091+0102) {k4}/{n} = {100 * k4 / max(n, 1):.2f}% (95% {lo(k4, n):.2f}-{up(k4, n):.2f}%) -> "
          f"{'PASS' if up(k4, n) <= 5 else 'FAIL' if lo(k4, n) > 5 else 'UNRESOLVED'}; >= 3 transits {k43}/{len(L3)} = "
          f"{100 * k43 / max(len(L3), 1):.2f}% (upper {up(k43, len(L3)):.2f}%)")
    print(f"  A3 strong (SNR >= 12, >= 3 tr) {len(S)}: no-cause losses {len(a3)} {[(x['toi'], round(x['snr'], 1)) for x in a3]}")
    print(f"  LEO gate losses: {sorted((x['toi'], round(x['snr'], 1), x['ntr'], x['detail']) for x in L if x['outcome'] == 'LEO gate')}")


if __name__ == "__main__":
    a = sys.argv; part = a[a.index("--part") + 1] if "--part" in a else "all"; rule = a[a.index("--rule") + 1] if "--rule" in a else "0085"
    keys = {l.strip() for l in open(a[a.index("--keys") + 1])} if "--keys" in a else None
    report(ledger(a[1], part, rule, keys), f"[{pathlib.Path(a[1]).name} part={part} rule={rule}]")
