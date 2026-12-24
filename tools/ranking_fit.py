"""Measured tables for vic/ranking.py, and the check of the score on stars already searched (decision 0036). Read-only except for the JSON.

  python tools/ranking_fit.py <live database> <database with difference images of the leads> [--write]"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import json, sqlite3, sys
import numpy as np, pandas as pd
END = "2026-12-16T16:22"; OUT = _p.Path(__file__).resolve().parents[1] / "vic" / "ranking.json"
SNR, NT, TM = [0, 6, 8, 9, 10, 12, 15, 20, 30, 50, 100, 1e4], [0, 2.5, 3.5, 4.5, 7.5, 1e5], [0, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 30]
ro = lambda p: sqlite3.connect(f"file:{p}?mode=ro", uri=True); c, l = ro(sys.argv[1]), ro(sys.argv[2]); S = _p.Path(sys.argv[1]).parent
I = pd.read_sql(f"SELECT exp_snr, n_transits, outcome, cdpp_ppm, depth_ppm, dur_h FROM injections WHERE dist='leo' AND exp_snr IS NOT NULL AND n_transits>0 AND utc<'{END}'", c)
a, b = np.digitize(I.n_transits, NT) - 1, np.clip(np.digitize(I.exp_snr, SNR) - 1, 0, len(SNR) - 2); n = np.zeros((len(NT) - 1, len(SNR) - 1)); k = n.copy()
np.add.at(n, (a, b), 1); np.add.at(k, (a, b), (I.outcome == "recovered") * 1.0); row, col = k.sum(1, keepdims=True) / n.sum(1, keepdims=True), k.sum(0) / np.maximum(n.sum(0), 1)
rec = (k + 10 * np.minimum(col * row / (k.sum() / n.sum()), 1)) / (n + 10)                  # ten pseudo-injections at the product of both margins
R = pd.read_sql(f"SELECT r.tic, r.nsec n, r.cdpp_ppm, t.tmag, t.teff, t.rad, t.priority old, t.known_toi FROM results r JOIN targets t ON t.tic=r.tic WHERE r.utc<'{END}'", c)
noise = R.groupby(np.clip(np.digitize(R.tmag, TM) - 1, 0, len(TM) - 2)).cdpp_ppm.quantile([.15, .5, .85]).unstack().reindex(range(len(TM) - 1)).interpolate(limit_direction="both")
T = dict(snr_edges=SNR, transit_edges=NT, tmag_edges=TM, recovery=rec.round(4).tolist(), noise=noise.round(1).values.tolist(), scale=1.0,
         snr_scale=round(float((I.exp_snr * I.cdpp_ppm / (I.depth_ppm * np.sqrt(I.n_transits * I.dur_h))).median()), 3), injections=len(I), stars=len(R), until=END)
OUT.exists() or OUT.write_text(json.dumps(T))
from vic import ranking as K
K.T = T; P = pd.read_parquet(S / "ffi_ctl.parquet").set_index("ID"); R = R.join(P[["rad", "Teff", "mass", "contratio", "logg"]].add_prefix("c_"), on="tic"); R["rad"] = R.c_rad.fillna(R.rad); R["teff"] = R.c_Teff.fillna(R.teff)
on = {i for i, v in l.execute("SELECT signal_id, verdict FROM ffi_diff WHERE source='signal'") if v == "ON_TARGET"}
lead = {t for i, t, p, s in l.execute("SELECT s.id, s.tic, s.period, r.status FROM signals s JOIN reviews r ON r.signal_id=s.id") if i in on and s != "DEMOTED" and p >= 1}
R = R[(R.rad <= 2) & ~(R.c_logg < 3.6)].reset_index(drop=True); y = R.tic.isin(lead).values; host = R.known_toi.notna().values
s = K.score(R.n, R.tmag, R.teff, R.rad, R.c_mass, R.c_contratio, host); T["scale"] = float(f"{y.sum() / s.sum():.5g}"); s = s * T["scale"]; old = R.old.values / np.where(host, 2.5, 1)
top = lambda v, f: np.argsort(np.argsort(-v, kind="stable")) < f * len(v); rng = np.random.default_rng(1); idx = np.flatnonzero(y)
print(f"{len(R)} stars up to 2 Rsun, {y.sum()} with a lead (P >= 1 d, image on target, not demoted)")
for nm, v in (("old priority", old), ("new score", s), ("sectors only", R.n + rng.random(len(R)) * 1e-3)):
    print(f"{nm:13s}", "  ".join(f"best {f:.0%} of stars: {y[top(v, f)].sum() / y.sum():.0%}" for f in (.1, .2, .3)), " 95% at 20%:", np.percentile([top(v, .2)[rng.choice(idx, len(idx))].mean() for _ in range(500)], [2.5, 97.5]).round(2))
print("calibration by fifth of the score (stars, predicted, found):", [(int(m.sum()), round(float(s[m].sum()), 1), int(y[m].sum())) for m in ((pd.qcut(pd.Series(s).rank(method="first"), 5, labels=False) == q).values for q in range(5))])
if "--write" in sys.argv: OUT.write_text(json.dumps(T, indent=1) + "\n"); print("written", OUT)
