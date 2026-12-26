"""Decision 0111 graded offline on a population run (0107+0108 with the 0107 relaxations only for >= 4 transits; feature-store transit counts).
  python tools/eval_0111.py RUN_ROOT holdout|dev|all"""

import sys; sys.path.insert(0, "/opt/vic/v4-report/tools")
import v52_eval as V
UD = V.UD
def verdict_b(s, sigs, ntr, nmin, relax_hi=True):
    v = s["verdict"]; fa = [t for t in (s.get("leo_fa") or []) if t != "FA:chases"]; snr = s.get("snr_pink") or 0
    fl = s.get("flags") or []; fl = fl if isinstance(fl, list) else [x for x in str(fl).replace(";", ",").split(",") if x]
    demoted = bool(s.get("demoted_by"))
    if demoted and "mask residual" in s["demoted_by"] and not V.still_evidence(s, sigs): v, demoted = "CANDIDATE", False
    if v not in ("CANDIDATE", "KNOWN") and not fl and not demoted and (s.get("fill") or 0) <= 0.15 and 8 < snr <= 20:
        if ntr >= nmin: rest = [t for t in fa if t not in ("FA:invalid_transits", "FA:dmm") and (snr <= 14.0 or t == UD)]
        else: rest = fa if (snr <= 14.0 or not relax_hi) else [t for t in fa if t == UD]
        if not rest: v = "CANDIDATE"
    if v == "CANDIDATE" and snr > 8 and UD in fa: v = "WEAK"
    return v, demoted
import json, glob, pathlib
root, part = sys.argv[1], sys.argv[2]
ntrm = V.ntr_map()
for nmin, rh in ((4, False),):
    rows = []
    for f in sorted(glob.glob(str(pathlib.Path(root) / "state/rulebench/planet_*.jsonl"))):
        for l in open(f):
            r = json.loads(l)
            if "error" in r or (part != "all" and r.get("part") != part): continue
            P = r["truth"]["period"]; s = next((s for s in r["signals"] if s.get("period") and abs(s["period"] / P - 1) < 0.01), None)
            if s is None: continue
            toi = r["key"].split(":")[1]; n = ntrm.get(toi, 0) or 0
            v, dem = verdict_b(s, r["signals"], n, nmin, rh)
            rows.append(dict(toi=toi, disp=r.get("disposition"), old=s["verdict"], new=v, snr=s.get("snr_pink") or 0, ntr=n,
                             residual=dem and "mask residual" in (s.get("demoted_by") or ""), flags=s.get("flags"), fa=s.get("leo_fa") or []))
    V.report(rows, f"[nmin={nmin} relax>14 for few-transit={rh}]")
