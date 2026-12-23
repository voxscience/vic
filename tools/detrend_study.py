"""Synthetic detrending study: depth retained in transit for median vs biweight at several windows,
for transit durations 2-18 h and stellar variability from quiet to strong. Writes state/detrend_study.ecsv."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import ROOT as DATA
import sys, pathlib, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from vic.prep import detrend
from vic.formats import ecsv

def lc(depth, dur_d, amp, per, seed):
    rng = np.random.default_rng(seed); t = np.arange(0, 27, 10 / 1440)
    f = 1 + amp * np.sin(2 * np.pi * t / per + rng.uniform(0, 6.28)) + 2e-4 * rng.standard_normal(len(t))
    tcs = np.arange(3.3, 26, 4.7)
    for tc in tcs: f[np.abs(t - tc) < dur_d / 2] -= depth
    return dict(t=t, f=f, n=np.ones(len(t)), cx=np.zeros(len(t)), cy=np.zeros(len(t)), sector=np.full(len(t), 1)), tcs

rows = []
for amp, per, label in ((0.0, 6, "quiet"), (1e-3, 6, "variable 0.1% / 6 d"), (3e-3, 6, "variable 0.3% / 6 d"),
                        (3e-3, 2, "variable 0.3% / 2 d")):
    for dur_h in (2, 4, 8, 13, 18):
        for method, w in (("median", 1.0), ("biweight", 0.5), ("biweight", 1.0), ("biweight", 1.5), ("biweight", 2.5)):
            kept, scat = [], []
            for seed in range(6):
                b, tcs = lc(1e-3, dur_h / 24, amp, per, seed)
                d = detrend(b, method, w)
                intr = np.min(np.abs(d["t"][:, None] - tcs[None]), axis=1) < dur_h / 48 * 0.6
                kept.append(-np.mean(d["r"][intr]) / 1e-3)
                scat.append(np.std(d["r"][~(np.min(np.abs(d["t"][:, None] - tcs[None]), axis=1) < dur_h / 24)]) * 1e6)
            rows.append(dict(star=label, dur_h=dur_h, method=method, window_d=w, depth_kept=round(float(np.mean(kept)), 3),
                             out_of_transit_rms_ppm=round(float(np.mean(scat)), 1)))
ecsv(DATA / "state" / "detrend_study.ecsv", rows, meta=dict(note="1000 ppm transits, 200 ppm white noise, 10-min bins, 6 seeds"))
import pandas as pd
df = pd.DataFrame(rows); df["cfg"] = df.method.str[:3] + df.window_d.astype(str)
print(df.pivot_table(index=["star", "dur_h"], columns="cfg", values="depth_kept").round(2).to_string())
print(df.pivot_table(index="star", columns="cfg", values="out_of_transit_rms_ppm").round(0).to_string())
