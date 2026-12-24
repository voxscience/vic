"""Decision 0083 stage 2: calibration loops by arithmetic on the feature store (tools/feature_store.py).
Each loop = one rule variant for one flag, measured on the development part with 5-fold cross-validation:
  select on 4 folds (maximise TFOP-FP catch subject to the one-sided 95% Clopper-Pearson upper bound on CP/KP flagged <= 2%, the A4
  limit by decision 0069), measure the selected variant on the held-out fold; the CV estimate is the pooled held-out result.
The sealed holdout (30%) is read only with --final and only for variants named on the command line (one use per decision).
  python tools/loop_engine.py FS.jsonl OUT_DIR            development loops: every variant, every fold, logged
  python tools/loop_engine.py FS.jsonl OUT_DIR --final FLAG=VARIANT [...]   holdout measurement of fixed variants"""
import sys, json, itertools, hashlib, pathlib as _p
from scipy.stats import beta, norm

LIMIT = 0.02


def cp_upper(k, n, a=0.05): return 1.0 if n == 0 else (1.0 if k >= n else float(beta.ppf(1 - a, k + 1, n - k)))
def cp_lower(k, n, a=0.05): return 0.0 if k == 0 else float(beta.ppf(a, k, n - k + 1))


def sec_req(c, lee, P, D):
    if not lee: return c
    n_eff = max(1.0, 0.5 * P / max(D, 1e-6)); return float(norm.isf(norm.sf(c) / n_eff))


def variants():
    """Every rule variant, as (flag, name, fires(row) -> bool|None). None = statistic missing (counted as not fired, reported)."""
    V = []
    for S, a, b in itertools.product(("v1", "rn"), (3.0, 3.5, 4.0, 4.5, 5.0, 6.0), (0.1, 0.2, 0.3)):
        V.append(("odd/even", f"{S} sig>{a} diff>{b}", lambda r, S=S, a=a, b=b: None if r[S].get("odd_even_diff") is None else
                  (r[S]["odd_even_sig"] > a and r[S]["odd_even_diff"] > b)))
    for S, c, lee, f in itertools.product(("v1", "rn"), (4.0, 5.0, 6.0, 7.0), (0, 1), (0.1, 0.15, 0.2, 0.3)):
        V.append(("secondary", f"{S} sig>{c}{' LEE' if lee else ''} depth>{f}", lambda r, S=S, c=c, lee=lee, f=f:
                  r[S]["secondary_sig"] > sec_req(c, lee, r["period"], r["dur_h"] / 24) and r[S]["secondary_ppm"] > f * r[S]["depth_ppm"]))
    # Kepler DR25 Robovetter occultation exemption (Coughlin et al. 2016 §A.3.3; Thompson et al. 2018 App. A.4.1.3): a significant
    # secondary is kept as a planet's own occultation when the implied geometric albedo < 1, Rp < 30 R_earth and the secondary is
    # < 10% of the primary. Variants with and without Vic's own depth-fraction requirement.
    def _ag(r, S):
        rho, d1, d2 = r.get("rho"), r[S].get("depth_ppm"), r[S].get("secondary_ppm")
        if not rho or not d1 or d1 <= 0 or d2 is None: return None
        a = 215.032 * (rho * (r["period"] / 365.25) ** 2) ** (1 / 3); return d2 * a * a / d1
    def _exempt(r, S):
        ag, rp = _ag(r, S), r[S].get("rp_re")
        return ag is not None and ag < 1.0 and (rp or 99) < 30 and r[S]["secondary_ppm"] < 0.1 * r[S]["depth_ppm"]
    for S, c, lee, f in itertools.product(("v1", "rn"), (4.0, 5.0, 6.0, 7.0), (0, 1), (0.0, 0.15)):
        V.append(("secondary", f"{S} sig>{c}{' LEE' if lee else ''} depth>{f} occ-exempt", lambda r, S=S, c=c, lee=lee, f=f:
                  r[S]["secondary_sig"] > sec_req(c, lee, r["period"], r["dur_h"] / 24) and r[S]["secondary_ppm"] > f * r[S]["depth_ppm"]
                  and not _exempt(r, S)))
    for cs, off, ss in itertools.product((4.0, 5.0, 6.0), (0.3, 0.5, 0.75, 1.0), (2.0, 3.0, 4.0)):
        V.append(("centroid", f"cen>{cs} src>={off}px src_sig>{ss}", lambda r, cs=cs, off=off, ss=ss: None if r["v1"].get("centroid_src_offset_px") is None else
                  (r["v1"]["centroid_sig"] > cs and r["v1"]["centroid_src_offset_px"] >= off and (r["v1"]["centroid_src_sig"] or 0) > ss)))
    for z, amp in itertools.product((4.0, 5.0, 6.0, 8.0), (0.2, 0.3, 0.5, 1.0)):
        V.append(("variable-star", f"v1 z>{z} amp>{amp}", lambda r, z=z, amp=amp: r["v1"]["var_z"] > z and r["v1"]["var_amp_ppm"] > amp * r["v1"]["depth_ppm"]))
    V.append(("variable-star", "LEO sinusoidal", lambda r: None if r.get("leo_why") is None else "FA:sinusoidal" in r["leo_why"]))
    # round 2 (decision 0083 A4 remediation): both tests must agree; or LEO with the v1 amplitude condition
    for z, amp in itertools.product((3.0, 4.0, 5.0), (0.1, 0.3, 0.5, 1.0)):
        V.append(("variable-star", f"LEO sinusoidal & v1 z>{z} amp>{amp}", lambda r, z=z, amp=amp: None if r.get("leo_why") is None else
                  ("FA:sinusoidal" in r["leo_why"] and r["v1"]["var_z"] > z and r["v1"]["var_amp_ppm"] > amp * r["v1"]["depth_ppm"])))
    for hi, lo in itertools.product((1.75, 2.0, 2.5, 3.0), (0.15, 0.2, 0.25, 0.33)):
        V.append(("duration-vs-star", f"ratio>{hi} or <{lo}", lambda r, hi=hi, lo=lo: r["v1"]["dur_ratio"] > hi or r["v1"]["dur_ratio"] < lo))
    for rp in (18.0, 20.0, 22.0, 25.0, 30.0):
        V.append(("too-large", f"Rp>{rp}", lambda r, rp=rp: None if r["v1"].get("rp_re") is None else r["v1"]["rp_re"] > rp))
    for ms in (0.5, 0.6, 0.7, 0.8):
        V.append(("one-transit-dominates", f"max_single>{ms}", lambda r, ms=ms: r["v1"]["max_single_frac"] > ms and r["v1"]["ntr"] >= 2))
    for ms, nt in itertools.product((0.6, 0.7, 0.8, 0.9), (3, 4)):
        V.append(("one-transit-dominates", f"max_single>{ms} & ntr>={nt}", lambda r, ms=ms, nt=nt: r["v1"]["max_single_frac"] > ms and r["v1"]["ntr"] >= nt))
    for h in (2.0, 3.0, 4.0):
        V.append(("not-in-both-halves", f"min half SNR<{h}", lambda r, h=h: r["v1"]["min_half_snr"] < h))
    V.append(("systematic-period", "production", lambda r: "systematic-period" in r["v1"]["flags"]))
    V.append(("too-few-transits", "production", lambda r: "too-few-transits" in r["v1"]["flags"]))
    for nt, sn in itertools.product((2, 3), (0.0, 10.0, 15.0, 20.0)):
        V.append(("too-few-transits", f"ntr<{nt}" + (f" & SNR<{sn}" if sn else ""), lambda r, nt=nt, sn=sn: r["v1"]["ntr"] < nt and (not sn or r["v1"]["snr_pink"] < sn)))
    return V


PRODUCTION = {"odd/even": "v1 sig>4.0 diff>0.2", "secondary": "v1 sig>5.0 depth>0.15", "centroid": "cen>5.0 src>=0.5px src_sig>3.0",
              "variable-star": "v1 z>5.0 amp>0.3", "duration-vs-star": "ratio>2.0 or <0.25", "too-large": "Rp>22.0",
              "one-transit-dominates": "max_single>0.6", "not-in-both-halves": "min half SNR<3.0", "systematic-period": "production",
              "too-few-transits": "production"}


def fold(r): return int(hashlib.sha256(f"fold:{r['tic']}".encode()).hexdigest(), 16) % 5


def count(rows, fn):
    k = n = miss = 0
    for r in rows:
        v = fn(r)
        if v is None: miss += 1; v = False
        n += 1; k += bool(v)
    return k, n, miss


def main():
    fs, out = sys.argv[1], _p.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    R = [json.loads(l) for l in open(fs)]; R = [r for r in R if "error" not in r and r.get("v1")]
    final = "--final" in sys.argv
    V = variants()
    if final:
        want = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--final") + 1:])
        H = [r for r in R if r["part"] == "holdout"]; res = []
        for flag, name, fn in V:
            if want.get(flag) != name: continue
            P_ = [r for r in H if r["label"] == "planet"]; F_ = [r for r in H if r["label"] == "false_positive"]
            kp, np_, _ = count(P_, fn); kf, nf, _ = count(F_, fn)
            res.append(dict(flag=flag, variant=name, planets=[kp, np_], planet_upper=cp_upper(kp, np_), fp=[kf, nf],
                            verdict="PASS" if cp_upper(kp, np_) <= LIMIT else ("FAIL" if cp_lower(kp, np_) > LIMIT else "UNRESOLVED")))
        (out / "holdout.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1)); return
    D = [r for r in R if r["part"] == "dev"]
    log = open(out / "loops.jsonl", "w"); nloops = 0; summary = {}
    for flag in dict.fromkeys(f for f, _, _ in V):
        fv = [(n, fn) for f, n, fn in V if f == flag]; held = {}
        for k in range(5):
            tr = [r for r in D if fold(r) != k]; te = [r for r in D if fold(r) == k]
            best = None
            for name, fn in fv:
                kp, np_, miss = count([r for r in tr if r["label"] == "planet"], fn); kf, nf, _ = count([r for r in tr if r["label"] == "false_positive"], fn)
                ok = cp_upper(kp, np_) <= LIMIT
                log.write(json.dumps(dict(loop=nloops, flag=flag, fold=k, variant=name, train_planets=[kp, np_], train_fp=[kf, nf], missing=miss, admissible=ok)) + "\n"); nloops += 1
                if ok and (best is None or kf / nf > best[1] or (kf / nf == best[1] and kp / np_ < best[2])): best = (name, kf / nf, kp / np_, fn)
            if best:
                kp, np_, _ = count([r for r in te if r["label"] == "planet"], best[3]); kf, nf, _ = count([r for r in te if r["label"] == "false_positive"], best[3])
                held[k] = dict(variant=best[0], planets=[kp, np_], fp=[kf, nf])
        # pooled held-out estimate of "select by the rule, then apply" and the full-dev rates of the production and most-chosen variants
        kp = sum(h["planets"][0] for h in held.values()); np_ = sum(h["planets"][1] for h in held.values())
        kf = sum(h["fp"][0] for h in held.values()); nf = sum(h["fp"][1] for h in held.values())
        chosen = max(set(h["variant"] for h in held.values()), key=lambda v: sum(h["variant"] == v for h in held.values())) if held else None
        full = {}
        for name, fn in fv:
            if name in (chosen, PRODUCTION.get(flag)):
                a, b, m = count([r for r in D if r["label"] == "planet"], fn); c, d, _ = count([r for r in D if r["label"] == "false_positive"], fn)
                e, f, _ = count([r for r in D if r["label"] == "false_alarm"], fn)
                full[name] = dict(planets=[a, b], planet_upper=round(cp_upper(a, b), 4), fp=[c, d], fa=[e, f], missing=m)
        summary[flag] = dict(cv_heldout_planets=[kp, np_], cv_planet_upper=round(cp_upper(kp, np_), 4) if np_ else None, cv_heldout_fp=[kf, nf],
                             folds_selected=[held.get(k, {}).get("variant") for k in range(5)], chosen=chosen, production=PRODUCTION.get(flag), dev_full=full)
    log.close(); summary["_loops"] = nloops; summary["_dev_rows"] = len(D)
    (out / "summary.json").write_text(json.dumps(summary, indent=1)); print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
