"""Decision 0107: judge each LEO-Vetter false-alarm test in the CANDIDATE gate (0085) on its own planet cost and catch.
Offline: population runs record every LEO test for every signal with fill <= 0.15 and red SNR > 8, so any subset of tests can be
re-applied without a new search. A signal is LEO-gated when it has no vet flag, fill <= 0.15, 8 < red SNR <= 20, no repeat
demotion, and is not CANDIDATE/KNOWN: under a subset S it becomes CANDIDATE iff no test in S fires.

  python tools/leo_gate_eval.py tests RUN_ROOT dev            per-test table (signals each test alone would stop), development part
  python tools/leo_gate_eval.py subset RUN_ROOT PART T1,T2..  CP/KP and FP reaching CANDIDATE with gate S vs the full gate
Selection rule (fixed in 0107 before the development table was produced for the 0100 run): see the decision record."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parent))
import sys, json, glob, pathlib
import pop_grade as G

FULL_EXCL = {"FA:chases"}   # 0085: chases already outside the gate


def signals(root, part):
    ntr = G.ntr_map(); out = []
    for f in sorted(glob.glob(str(pathlib.Path(root) / "state/rulebench/planet_*.jsonl"))):
        for l in open(f):
            r = json.loads(l)
            if "error" in r or r.get("part") != part: continue
            P = r["truth"]["period"]
            s = next((s for s in r["signals"] if s.get("period") and abs(s["period"] / P - 1) < 0.01), None)
            toi = r["key"].split(":")[1]
            if s is None: continue
            fa = [x for x in (s.get("leo_fa") or []) if x not in FULL_EXCL]
            snr = s.get("snr_pink") or 0
            gated = (s["verdict"] not in ("CANDIDATE", "KNOWN") and not s.get("flags") and (s.get("fill") or 0) <= 0.15
                     and 8 < snr <= 20 and not s.get("demoted_by") and bool(fa))
            out.append(dict(toi=toi, disp=r.get("disposition"), verdict=s["verdict"], fa=fa, gated=gated, ntr=ntr.get(toi, 0), snr=snr))
    return out


def tests(root, part):
    S = signals(root, part); G_ = [s for s in S if s["gated"]]
    pl = [s for s in S if s["disp"] in ("CP", "KP")]; fp = [s for s in S if s["disp"] == "FP"]
    names = sorted({t for s in G_ for t in s["fa"]})
    print(f"part={part}: found CP/KP {len(pl)}, FP {len(fp)}; LEO-gated CP/KP {sum(s['disp'] in ('CP','KP') for s in G_)}, FP {sum(s['disp']=='FP' for s in G_)}")
    print("| test | CP/KP it alone stops | FP it alone stops | CP/KP stopped (any) | FP stopped (any) | LR (FP rate / planet rate) |")
    print("|---|---|---|---|---|---|")
    for t in names:
        a_pl = sum(1 for s in G_ if s["disp"] in ("CP", "KP") and s["fa"] == [t]); a_fp = sum(1 for s in G_ if s["disp"] == "FP" and s["fa"] == [t])
        n_pl = sum(1 for s in G_ if s["disp"] in ("CP", "KP") and t in s["fa"]); n_fp = sum(1 for s in G_ if s["disp"] == "FP" and t in s["fa"])
        lr = (n_fp / len(fp)) / (n_pl / len(pl)) if n_pl else float("inf")
        print(f"| {t} | {a_pl} | {a_fp} | {n_pl} | {n_fp} | {lr:.2f} |")


def reach0107(s):
    """Decision 0107 applied offline to a recorded signal."""
    if s["verdict"] in ("CANDIDATE", "KNOWN"): return True
    if not s["gated"]: return False
    fa = [t for t in s["fa"] if t not in ("FA:invalid_transits", "FA:dmm")]
    fa = [t for t in fa if s["snr"] <= 14.0 or t == "FA:unphysical_duration"]
    return not fa


def rule0107(root, part):
    from pop_grade import mcnemar
    S = signals(root, part)
    for lab, sel in (("CP/KP", lambda s: s["disp"] in ("CP", "KP")), ("CP/KP >=3 tr", lambda s: s["disp"] in ("CP", "KP") and s["ntr"] >= 3),
                     ("FP", lambda s: s["disp"] == "FP")):
        X = [s for s in S if sel(s)]; full = sum(s["verdict"] in ("CANDIDATE", "KNOWN") for s in X); new = sum(reach0107(s) for s in X)
        print(f"{lab}: n={len(X)} CANDIDATE 0085 {full} -> 0107 {new} (+{new - full}); one-sided McNemar p = {mcnemar(0, new - full):.4f}")
        if lab != "FP": print("   rescued:", sorted((s["toi"], round(s["snr"], 1), s["ntr"]) for s in X if reach0107(s) and s["verdict"] not in ("CANDIDATE", "KNOWN")))


def subset(root, part, keep):
    keep = set(keep.split(",")) if keep else set(); S = signals(root, part)
    reach = lambda s, k: s["verdict"] in ("CANDIDATE", "KNOWN") or (s["gated"] and not (set(s["fa"]) & k))
    for lab, sel in (("CP/KP", lambda s: s["disp"] in ("CP", "KP")), ("CP/KP >=3 tr", lambda s: s["disp"] in ("CP", "KP") and s["ntr"] >= 3),
                     ("FP", lambda s: s["disp"] == "FP")):
        X = [s for s in S if sel(s)]; full = sum(reach(s, {"*"}) for s in X)
        # full gate: any FA test stops a gated signal (reach with keep = all names)
        alln = {t for s in X for t in s["fa"]}; full = sum(reach(s, alln) for s in X); new = sum(reach(s, keep) for s in X)
        print(f"{lab}: n={len(X)} CANDIDATE full gate {full} -> subset {new} (+{new - full})")


if __name__ == "__main__":
    {"tests": lambda: tests(sys.argv[2], sys.argv[3]), "rule0107": lambda: rule0107(sys.argv[2], sys.argv[3]), "subset": lambda: subset(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")}[sys.argv[1]]()
