"""Do any public ground-based time-series observations on ExoFOP cover our predicted transits?"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import json, requests, sqlite3, numpy as np
from astropy.time import Time
c = sqlite3.connect(vpath("state/vic.db"))
for tic in (160585062, 270494650, 262843927, 306363166):
    f = json.loads(c.execute("select fit from reviews where tic=? and fit is not null order by score desc", (tic,)).fetchone()[0])
    P, T0, eP, eT, T14 = f["period"], f["epoch_bjd"], f["period_err"], f["epoch_err"], f["duration_h"] / 24
    if tic == 306363166:
        e = json.load(open(vpath("state/toi4719_ephemeris.json"))); P, T0, eP, eT = e["P"], e["T0_bjd"], e["P_err"], e["T0_err_d"]
    j = requests.get(f"https://exofop.ipac.caltech.edu/tess/target.php?id={tic}&json", timeout=60).json()
    print(f"\n=== TIC {tic}: P={P:.5f} T0={T0:.4f} T14={T14*24:.2f} h")
    for ts in j.get("time_series", []):
        date = ts.get("tsdate"); dur = float(ts.get("tsdur") or 0) / 1440
        if not date: continue
        # observation night: assume the run is centred on local midnight unless a file says otherwise; list all predicted transits that night
        jd0 = Time(date + "T00:00:00", scale="utc").jd
        n = np.arange(np.floor((jd0 - 1 - T0) / P), np.ceil((jd0 + 1.5 - T0) / P) + 1)
        tc = T0 + n * P; sig = np.hypot(eT, np.abs(n) * eP)
        near = [(float(t), float(s)) for t, s in zip(tc, sig) if jd0 - 0.5 <= t <= jd0 + 1.5]
        print(f"  {date} {ts.get('tstel')} {ts.get('tsfilt')} dur={ts.get('tsdur')} min cover={ts.get('tstcov')} for={ts.get('tstoi')} "
              f"obsid={ts.get('tsobid')} tag={ts.get('tstag')} -> predicted transits that UT day: "
              + (", ".join(f"{Time(t, format='jd').iso[:16]} UT +/-{s*1440:.0f} min" for t, s in near) or "none"))
    for fl in j.get("files", []):
        if fl.get("ftype") == "Light_Curve" and any(k in fl["fname"] for k in ("measurements", "notes", "NEB")):
            print("   file", fl["fid"], fl["fname"])
