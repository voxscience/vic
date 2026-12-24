"""Own classifier (decision 0027), SHADOW. Gradient-boosted trees on the numbers the search stores for every TCE.

  /opt/vic/venv-tri/bin/python tools/own_model.py [--db <copy.db>] [--write]      (the TRICERATOPS environment has scikit-learn)

Planets: injected planets found at the right period. False alarms: TCEs of scrambled and inverted copies. Each star is in one fold only;
every number quoted comes from stars the model has not seen. Scores are calibrated (isotonic) on held-out folds, never on the
training split. Marked PRELIMINARY below 300 TCEs or 100 stars on either side. It knows false alarms, not eclipsing binaries: those are
tested separately on catalogued objects. --write stores scores of real TCEs in the table scores."""
import json, math, os, re, sqlite3, sys, numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
ROOT = os.environ.get("VIC_ROOT", "/var/lib/vic"); DB = sys.argv[sys.argv.index("--db") + 1] if "--db" in sys.argv else f"{ROOT}/state/vic.db"
F = ["period", "dur_h", "depth_ppm", "snr", "sde", "ntr", "rp_re", "odd_even_sig", "odd_even_diff", "secondary_sig", "secondary_ppm", "max_single_frac", "min_half_snr", "centroid_sig", "var_z", "var_amp_ppm", "dur_ratio"]
L = ["MES", "SHP", "CHI", "med_chases", "mean_chases", "max_SES", "DMM", "sig_pri", "sig_sec", "sig_ter", "sig_pos", "Fred", "N_transit", "new_N_transit", "new_MES", "trap_aic", "line_aic", "transit_aic", "sine_sig", "sig_r", "sig_w"]
num = lambda v: np.nan if v is None else float(v)

def load(c, where):
    rows = []
    for r in c.execute(f"SELECT t.id, t.tic, t.source, t.signal_id, t.known, t.verdict, l.metrics, {','.join('t.' + f for f in F)} FROM tces t LEFT JOIN leo_metrics l ON l.tce_id=t.id WHERE {where}"):
        m = json.loads(r[6]) if r[6] else {}; x = [num(v) for v in r[7:]]
        rows.append(dict(tic=r[1], src=r[2], sid=r[3], known=r[4], verdict=r[5], x=x + [num(m.get(k)) for k in L] + [x[10] / max(x[2], 1e-9), x[15] / max(x[2], 1e-9)]))
    return rows

def model(): return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.06, max_leaf_nodes=15, min_samples_leaf=15, l2_regularization=1.0, class_weight="balanced", random_state=1)

def folds(tics, k=5):
    u = np.random.default_rng(1).permutation(np.unique(tics)); f = {t: i % k for i, t in enumerate(u)}; return np.array([f[t] for t in tics])

def main():
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); R = load(c, "(t.source='inject' AND t.is_injection=1) OR t.source IN ('scramble','invert')")
    y = np.array([r["src"] == "inject" for r in R], int); X = np.array([r["x"] for r in R]); tic = np.array([r["tic"] for r in R]); ns = [len(np.unique(tic[y == v])) for v in (1, 0)]; nt = [int((y == v).sum()) for v in (1, 0)]
    if min(nt) < 50 or min(ns) < 10: sys.exit(f"too few TCEs: planets, false alarms {nt} on {ns} stars")
    k = folds(tic); raw = np.full(len(y), np.nan)
    for i in range(5):
        a, b = k != i, k == i
        if b.any() and len(set(y[a])) == 2: raw[b] = model().fit(X[a], y[a]).predict_proba(X[b])[:, 1]
    ok = np.isfinite(raw); cal = np.full(len(y), np.nan)
    for i in range(5):                              # calibration for fold i from the held-out scores of the other folds
        a, b = ok & (k != i), ok & (k == i)
        if b.any(): cal[b] = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip").fit(raw[a], y[a], sample_weight=np.where(y[a] == 1, 1 / max((y[a] == 1).sum(), 1), 1 / max((y[a] == 0).sum(), 1))).predict(raw[b])
    now_ = np.array([r["verdict"] == "CANDIDATE" for r in R]); out = dict(planets=nt[0], false_alarms=nt[1], stars=ns, preliminary=min(nt) < 300 or min(ns) < 100, cuts=[])
    s0 = np.sort(raw[ok & (y == 0)])[::-1]
    for fa in (0, 0.01, 0.05):
        n = int(math.floor(fa * len(s0))); cut = s0[n] if n < len(s0) else 0; out["cuts"].append(dict(false_alarm_share=fa, kept=round(float((raw[ok & (y == 1)] > cut).mean()), 3)))
    out["candidate_rule_now"] = dict(kept=round(float(now_[y == 1].mean()), 3), false_alarm_share=round(float(now_[y == 0].mean()), 4)); b = ok & (cal >= 0.5)
    out["calibrated_0.5"] = dict(kept=round(float(b[y == 1].mean()), 3), false_alarm_share=round(float(b[y == 0].mean()), 4))
    final = model().fit(X, y); iso = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip").fit(raw[ok], y[ok]); K = load(c, "t.source='real' AND t.signal_id IS NOT NULL"); seen = set(tic.tolist()); K = [r for r in K if r["tic"] not in seen]
    if K:
        p = iso.predict(final.predict_proba(np.array([r["x"] for r in K]))[:, 1]); eb = np.array([bool(re.search("false positive|EB", r["known"] or "")) for r in K]); pl = np.array([bool(r["known"]) for r in K]) & ~eb
        out["known_objects"] = dict(planets_or_candidates=int(pl.sum()), median_score=round(float(np.median(p[pl])), 2) if pl.any() else None, binaries=int(eb.sum()), median_score_binaries=round(float(np.median(p[eb])), 2) if eb.any() else None)
        if "--write" in sys.argv:
            w = sqlite3.connect(DB, timeout=60)
            w.executemany("INSERT OR REPLACE INTO scores(signal_id, tic, model, score, label, detail, utc) VALUES(?,?,?,?,?,?,strftime('%Y-%m-%dT%H:%M:%SZ','now'))", [(r["sid"], r["tic"], "own-gbt", float(v), "preliminary" if out["preliminary"] else None, None) for r, v in zip(K, p)]); w.commit(); out["written"] = len(K)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
