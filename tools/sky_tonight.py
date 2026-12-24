"""Which CANDIDATE stars are up in a dark sky tonight from a given site."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import os, sqlite3, sys, numpy as np, warnings
warnings.filterwarnings("ignore")
from astropy.time import Time
from astropy.coordinates import EarthLocation, SkyCoord, AltAz, get_sun
import astropy.units as u
# Observing site: VIC_SITE="lat,lon,height_m,label" (default: Kitt Peak, a public observatory)
_site = (os.environ.get("VIC_SITE") or "31.958,-111.598,2096,Kitt Peak").split(",")
lat, lon, height, label = float(_site[0]), float(_site[1]), float(_site[2]), ",".join(_site[3:]) or "site"
site = EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=height * u.m)
c = sqlite3.connect(vpath("state/vic.db"))
rows = c.execute("""select s.tic, s.period, s.depth_ppm, s.snr, s.rp_re, t.ra, t.dec, t.tmag, t.teff, t.rad
                    from signals s join targets t using(tic) where s.verdict='CANDIDATE' and t.ra is not null""").fetchall()
# tonight 16:00 local (21:00 UTC) to 08:00 local next morning, every 10 min
t = Time("2026-12-13 21:00") + np.arange(0, 16 * 60 + 1, 10) * u.min
frame = AltAz(obstime=t, location=site)
sun = get_sun(t).transform_to(frame).alt.deg
dark = sun < -18
print("astronomical darkness (local):", (t[dark][0] - 5 * u.hour).iso[11:16], "to", (t[dark][-1] - 5 * u.hour).iso[11:16])
out = []
for tic, P, dep, snr, rp, ra, dec, tmag, teff, rad in rows:
    alt = SkyCoord(ra * u.deg, dec * u.deg).transform_to(frame).alt.deg
    a = np.where(dark, alt, -90)
    hours_above_30 = (a > 30).sum() / 6
    if a.max() > 0:
        k = int(np.argmax(a))
        out.append((hours_above_30, a.max(), (t[k] - 5 * u.hour).iso[11:16], tic, P, dep, snr, rp, ra, dec, tmag, teff, rad))
out.sort(reverse=True)
print(f"{len(rows)} candidates; {sum(1 for o in out if o[0] > 0)} reach 30 deg altitude in full darkness tonight")
print("hrs>30  maxAlt  best(local)  TIC  P(d)  depth  SNR  Rp(Re)  RA  Dec  Tmag  Teff  R*")
for o in out:
    if o[0] > 0:
        h, amax, best, tic, P, dep, snr, rp, ra, dec, tmag, teff, rad = o
        print(f"{h:5.1f} {amax:6.0f} {best:>8} {tic:>10} {P:8.3f} {dep:6.0f} {snr:5.1f} {rp:5.1f} {ra:7.2f} {dec:+6.1f} {tmag:5.1f} {teff or 0:5.0f} {rad or 0:4.2f}")
