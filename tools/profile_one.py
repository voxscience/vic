import sys, time, numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from concurrent.futures import ThreadPoolExecutor
from vic.fetch import products, download_star
from vic.prep import binlc, detrend
from vic.bls_gpu import search, sde, freq_grid
from vic.vet import refine, vet, single_events
tic = int(sys.argv[1]) if len(sys.argv) > 1 else 98796344
T = time.time
t = T(); pl = products([tic]); print("query", round(T() - t, 1), flush=True)
with ThreadPoolExecutor(12) as pool:
    t = T(); lc = download_star(tic, pl[tic], pool); print("download", round(T() - t, 1), len(lc["t"]), flush=True)
t = T(); b = binlc(lc); print("bin", round(T() - t, 2), len(b["t"]), flush=True)
t = T(); d = detrend(b); print("detrend", round(T() - t, 2), len(d["t"]), flush=True)
rho = 0.27 / 0.27**3
t = T(); fg = freq_grid(d["t"].max() - d["t"].min(), rho, 0.5, 100, 3); print("grid", round(T() - t, 2), len(fg), flush=True)
w = 1 / d["sig"]**2; y = d["r"] - np.average(d["r"], weights=w)
t = T(); out = search(d["t"], y, w, rho, 0.5, 100, 3); print("gpu search", round(T() - t, 2), flush=True)
t = T(); snr, s = sde(out["power"]); i = int(np.argmax(snr)); print("sde", round(T() - t, 2), "P", 1 / out["freq"][i], snr[i], s[i], flush=True)
P = 1 / out["freq"][i]; nb = out["nb"][i]; D = out["dur"][i] / nb * P; t0 = out["tmean"] + (out["start"][i] + out["dur"][i] / 2) / nb * P
t = T(); r = refine(d["t"], y, w, P, t0, D, rho); print("refine", round(T() - t, 2), r, flush=True)
t = T(); v = vet(d, *r, rho, 0.27, []); print("vet", round(T() - t, 2), v, flush=True)
t = T(); se = single_events(d, 12); print("single", round(T() - t, 2), se, flush=True)
