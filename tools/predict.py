"""Upcoming transit predictions (12 months) with uncertainties, visibility from the observing site (VIC_SITE), and future TESS sectors."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import os, json, sqlite3, numpy as np, pandas as pd, warnings, pathlib
warnings.filterwarnings("ignore")
from astropy.time import Time
from astropy.coordinates import EarthLocation, SkyCoord, AltAz, get_sun
import astropy.units as u
c = sqlite3.connect(vpath("state/vic.db"))
# Observing site: VIC_SITE="lat,lon,height_m,label" (default: Kitt Peak, a public observatory)
_site = (os.environ.get("VIC_SITE") or "31.958,-111.598,2096,Kitt Peak").split(",")
lat, lon, height, label = float(_site[0]), float(_site[1]), float(_site[2]), ",".join(_site[3:]) or "site"
site = EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=height * u.m)
items = {"A": (306363166, None), "B": (160585062, 17.39), "C": (270494650, 16.087), "D": (262843927, 30.23)}
out = pathlib.Path(vpath("state/predictions")); out.mkdir(exist_ok=True)
now = Time("2026-12-13 22:00"); end = now + 365 * u.day
for k, (tic, Papprox) in items.items():
    rows = c.execute("select fit from reviews where tic=? and fit is not null", (tic,)).fetchall()
    fits = [json.loads(r[0]) for r in rows]
    f = min(fits, key=lambda x: abs(x["period"] - Papprox)) if Papprox else fits[0]
    P, T0, eP, eT, T14 = f["period"], f["epoch_bjd"], f["period_err"], f["epoch_err"], f["duration_h"] / 24
    if k == "A":
        e = json.load(open(vpath("state/toi4719_ephemeris.json"))); P, T0, eP, eT = e["P"], e["T0_bjd"], e["P_err"], e["T0_err_d"]
    ra, dec, tmag = c.execute("select ra, dec, tmag from targets where tic=?", (tic,)).fetchone()
    star = SkyCoord(ra * u.deg, dec * u.deg)
    n = np.arange(np.ceil((now.jd - T0) / P), np.floor((end.jd - T0) / P) + 1)
    tc = T0 + n * P; sig = np.hypot(eT, np.abs(n) * eP)
    recs = []
    for t, s in zip(tc, sig):
        # BJD vs JD differ by <9 min; fine for scheduling with the stated uncertainty
        times = Time(t, format="jd") + np.linspace(-T14 / 2 - 0.02, T14 / 2 + 0.02, 9) * u.day
        fr = AltAz(obstime=times, location=site)
        alt = star.transform_to(fr).alt.deg; sun = get_sun(times).transform_to(fr).alt.deg
        recs.append(dict(item=k, tic=tic, mid_utc=Time(t, format="jd").iso[:16], mid_bjd=round(t, 5), unc_min=round(s * 1440, 1),
                         duration_h=round(T14 * 24, 2), site_full_transit_visible=bool((alt > 25).all() and (sun < -12).all()),
                         site_min_alt=round(float(alt.min()), 1)))
    df = pd.DataFrame(recs); df.to_csv(out / f"{k}_TIC{tic}_transits_next12mo.csv", index=False)
    vis = df[df.site_full_transit_visible]
    print(f"\n{k} TIC {tic} Tmag {tmag:.1f} Dec {dec:+.1f}: P={P:.5f}, {len(df)} transits in 12 months, uncertainty now "
          f"{df.unc_min.iloc[0]:.0f}-{df.unc_min.iloc[-1]:.0f} min; full transit visible from {label}: {len(vis)}")
    print(df.head(4).to_string(index=False))
    if len(vis): print(f"  {label} nights:", ", ".join(vis.mid_utc.head(6)))
    try:
        import tess_stars2px as tp
        r = tp.tess_stars2px_function_entry([tic], [ra], [dec])
        print("  TESS sectors (pointing table in tess-point):", sorted(set(int(s) for s in r[3] if s > 0))[-8:])
    except Exception as e:
        print("  tess-point:", e)
