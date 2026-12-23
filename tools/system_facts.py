"""Plain-language facts for a star system: ExoFOP stellar parameters, constellation, nearby bright star,
derived orbit/temperature for each planet or candidate, visibility from the observing site (VIC_SITE)."""
import os, json, sys, requests, numpy as np
from astropy.coordinates import SkyCoord, get_constellation
import astropy.units as u

tic = int(sys.argv[1]); cands = [tuple(map(float, x.split(":"))) for x in sys.argv[2:]]  # period:rp_re
j = requests.get(f"https://exofop.ipac.caltech.edu/tess/target.php?id={tic}&json", timeout=60).json()
sp = [s for s in j.get("stellar_parameters", []) if s.get("teff")]
print("stellar_parameters rows:", len(sp))
for s in sp[:4]:
    print({k: s.get(k) for k in ("prov", "teff", "logg", "rad", "mass", "dist", "met", "lum", "dens", "spuser")})
mags = {m.get("band"): m.get("value") for m in j.get("magnitudes", [])}
print("mags:", {k: mags[k] for k in list(mags)[:12]})
c = j.get("coordinates", {}); print("coords:", {k: c.get(k) for k in ("ra", "dec", "pm_ra", "pm_dec")})
bi = j.get("basic_info", {}); print("basic:", {k: bi.get(k) for k in list(bi)[:20]})
ra, dec = float(c.get("ra")), float(c.get("dec"))
sc = SkyCoord(ra, dec, unit="deg")
print("constellation:", get_constellation(sc))
eta = SkyCoord("16h17m30.3s +75d45m19s"); print("sep from eta UMi (deg):", round(sc.separation(eta).deg, 2))
polaris = SkyCoord("02h31m49s +89d15m51s"); print("sep from Polaris (deg):", round(sc.separation(polaris).deg, 1))
_site = (os.environ.get("VIC_SITE") or "31.958,-111.598,2096,Kitt Peak").split(",")
_lat, _label = float(_site[0]), ",".join(_site[3:]) or "site"
print(f"{_label} (lat {_lat:.2f}): circumpolar" if dec > 90 - abs(_lat) else "not circumpolar")
s0 = sp[0]
M = float(s0.get("mass") or 0.7); R = float(s0.get("rad")); T = float(s0.get("teff"))
L = R ** 2 * (T / 5772) ** 4
for P, rp in cands:
    a = (M * (P / 365.25) ** 2) ** (1 / 3)
    S = L / a ** 2; teq = 278.6 * (L ** 0.25) / np.sqrt(a)
    print(f"P={P}: a={a:.3f} AU, insolation={S:.1f} x Earth, Teq(A=0)={teq:.0f} K ({teq-273:.0f} C), Rp={rp}")
print("L/Lsun=", round(L, 3), "M=", M, "R=", R, "T=", T)
