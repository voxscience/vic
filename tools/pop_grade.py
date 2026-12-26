"""Grade a population run against a paired baseline (decisions 0097, 0100, 0102 marks; 0099 A3/A3b; 0091 A4).
  python tools/pop_grade.py RUN_ROOT BASE_ROOT [--csv OUT.csv]
RUN_ROOT and BASE_ROOT are rule_bench roots (state/rulebench/planet_*.jsonl). Only keys present (without error) in both are paired.
Transit counts come from the 0083 feature store at Vic's ephemeris (~/m3/fs2/fs.jsonl), as in population_v5_e92fa4f.csv."""
import sys, json, glob, csv, pathlib
from scipy.stats import beta, binomtest

FS = "~/m3/fs2/fs.jsonl"
up = lambda k, n: 100 * beta.ppf(.95, k + 1, n - k) if n else float("nan")
lo = lambda k, n: 100 * beta.ppf(.05, k, n - k + 1) if k else 0.0


def ntr_map():
    m = {}
    for l in open(FS):
        x = json.loads(l)
        if "error" not in x and x.get("v1"): m[x["toi"]] = x["v1"]["ntr"]
    return m


def rows(root, ntr):
    out = {}
    for f in sorted(glob.glob(str(pathlib.Path(root) / "state/rulebench/planet_*.jsonl"))):
        for l in open(f):
            r = json.loads(l)
            if "error" in r: continue
            tic, toi = r["key"].split(":"); P = r["truth"]["period"]
            s = next((s for s in r["signals"] if s.get("period") and abs(s["period"] / P - 1) < 0.01), None)
            fl = (s or {}).get("flags") or ""; fl = ";".join(fl) if isinstance(fl, list) else fl.replace(",", ";")
            out[r["key"]] = dict(toi=toi, tic=tic, disposition=r.get("disposition"), part=r.get("part"), catalogue_period_d=round(P, 6),
                                 status="found" if s else "not_found", found_period_d=round(s["period"], 6) if s else "",
                                 snr_red=round(s.get("snr_pink") or 0, 2) if s else "", verdict=s["verdict"] if s else "", flags=fl,
                                 leo_fa=";".join(s.get("leo_fa") or []) if s else "", repeat_demotion=int(bool(s.get("demoted_by"))) if s else "",
                                 n_transits=ntr.get(toi, ""))
    return out


def leo_rej(r):
    fa = [x for x in (r["leo_fa"] or "").split(";") if x and x != "FA:chases"]
    s = float(r["snr_red"] or 0)
    return bool(fa) and 8 < s <= 20 and r["verdict"] not in ("CANDIDATE", "KNOWN")


def mcnemar(a, b):
    """one-sided exact McNemar: b = pairs that changed in the tested direction, a = opposite."""
    n = a + b
    return binomtest(b, n, 0.5, alternative="greater").pvalue if n else 1.0


def grade(R, B):
    keys = sorted(set(R) & set(B)); out = {"paired": len(keys)}
    cand = lambda r: r["verdict"] == "CANDIDATE"
    for lab, disp in (("FP", ("FP",)), ("CPKP", ("CP", "KP"))):
        ks = [k for k in keys if R[k]["disposition"] in disp]
        up_, dn = sum(1 for k in ks if cand(R[k]) and not cand(B[k])), sum(1 for k in ks if cand(B[k]) and not cand(R[k]))
        out[lab] = dict(n=len(ks), cand_run=sum(cand(R[k]) for k in ks), cand_base=sum(cand(B[k]) for k in ks), gained=up_, lost=dn,
                        p_rise=mcnemar(dn, up_), p_fall=mcnemar(up_, dn))
    for name, T in (("run", R), ("base", B)):
        F = [T[k] for k in keys if T[k]["disposition"] in ("CP", "KP") and T[k]["status"] == "found"]
        n = len(F); k1 = sum(1 for r in F if r["flags"]); k2 = sum(1 for r in F if r["flags"] or leo_rej(r))
        a2 = [r["toi"] for r in F if r["repeat_demotion"] == 1 and r["verdict"] != "CANDIDATE"]
        S = [r for r in F if float(r["snr_red"] or 0) >= 12 and r["n_transits"] not in ("", None) and float(r["n_transits"]) >= 3]
        c = sum(1 for r in S if r["verdict"] == "CANDIDATE")
        a3 = [(r["toi"], r["verdict"], r["flags"], r["leo_fa"]) for r in S if r["verdict"] != "CANDIDATE" and not r["flags"]]
        out[name] = dict(found=n, A4_flags=(k1, round(100 * k1 / max(n, 1), 2), round(up(k1, n), 2)),
                         A4_with_leo=(k2, round(100 * k2 / max(n, 1), 2), round(lo(k2, n), 2), round(up(k2, n), 2)),
                         A2=a2, A3b=(c, len(S), round(100 * c / max(len(S), 1), 2), round(lo(c, len(S)), 2)), A3_no_flag=a3)
    return out


if __name__ == "__main__":
    ntr = ntr_map(); R = rows(sys.argv[1], ntr); B = rows(sys.argv[2], ntr)
    g = grade(R, B); print(json.dumps(g, indent=1, default=str))
    if "--csv" in sys.argv:
        out = sys.argv[sys.argv.index("--csv") + 1]; F = list(next(iter(R.values())).keys())
        with open(out, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=F); w.writeheader(); w.writerows(R[k] for k in sorted(R))
