import time, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from concurrent.futures import ThreadPoolExecutor
from vic.fetch import products, download_star
tics = [150428135, 307210830]
t0 = time.time(); pl = products(tics); print("query s", round(time.time() - t0, 1))
for t in tics:
    print(t, len(pl[t]), [(s, k) for s, k, u in pl[t]][:40])
with ThreadPoolExecutor(12) as pool:
    t0 = time.time(); lc = download_star(150428135, pl[150428135], pool)
    print("download s", round(time.time() - t0, 1), len(lc["t"]), lc["n2min"], lc["nffi"], lc["meta"])
