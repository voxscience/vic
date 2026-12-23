"""Shadow count of the VETTED tier as the council report defines it: passed the search tests, the review and the difference image;
TRICERATOPS is not applied (it stays a SILVER/GOLD criterion). Changes nothing.

  VIC_ROOT=<private root of tools/lead_images.py> python tools/vetted_shadow.py"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import json, math
from collections import Counter
from scipy.stats import chi2
from vic import numbers as N
from vic.db import connect
c = connect(); stars = c.execute("SELECT COUNT(*) FROM results").fetchone()[0]; per = lambda n: f"{n} ({1000 * n / stars:.3f} per 1,000)"
img = dict(c.execute("SELECT signal_id, verdict FROM ffi_diff WHERE source='signal' ORDER BY id")); T = Counter(); P = []
for i, tic, st, d in c.execute("SELECT r.signal_id, r.tic, r.status, r.deep FROM reviews r JOIN signals s ON s.id=r.signal_id WHERE r.status IN ('STRONG','SHORTLIST','OUTBOX','INCOMPLETE','DEMOTED')"):
    j = json.loads(d or "{}"); R = [str(x) for x in (j.get("reasons") or [])]; other = [x for x in R if not x.startswith("TRICERATOPS")]
    if st == "DEMOTED" and (not R or other): continue
    deep = "deep checks done" if j.get("snr") else "deep checks waiting"; v = img.get(i, "image not run"); px = j.get("diff_sigma")
    if isinstance(px, (int, float)) and px > 3: v = "OFF_TARGET"                     # the 2-minute pixel test failed
    T[(deep, v)] += 1
    if v == "ON_TARGET": P.append((i, tic, deep, st))
print("stars", stars); [print(f"{n:5d}  {k[0]}, {k[1]}") for k, n in sorted(T.items())]
done = [p for p in P if p[2] == "deep checks done"]; print("new, VETTED without TRICERATOPS:", per(len(done)), "| of these demoted today only by TRICERATOPS:", sum(p[3] == "DEMOTED" for p in done)); print("image passed, deep checks waiting:", per(len(P) - len(done)))
kn = [r for r in N.vetted(c) if r["cls"] == "known"]; print("known planets and TOIs that pass the search tests (no image test run on them):", per(len(kn)), "on", len({r["tic"] for r in kn}), "stars")
C = [r for r in N.completeness(c) if not r["snr"].startswith(("0-", "5-", "7-", "8-"))]; print("completeness of the search, expected SNR >= 9:", f"{sum(r['recovered'] for r in C)}/{sum(r['injected'] for r in C)} = {sum(r['recovered'] for r in C) / sum(r['injected'] for r in C):.2f}")
e = N.escapes(c, "scramble"); k, n = sum(b["candidates"] for b in e["bins"]), e["copies"]; lo, hi = (chi2.ppf(.025, 2 * k) / 2 if k else 0) / n, chi2.ppf(.975, 2 * k + 2) / 2 / n
print(f"scrambled copies: {k} false in {n}: expected false CANDIDATEs among {stars} stars {stars * k / n:.0f} ({stars * lo:.0f}-{stars * hi:.0f}), before the review and the image test")
