"""Two-planet tests for a pair of signals on one star (decision 0010 companion rule).
 T1 not an alias: the period ratio is more than 5 sigma from every n/m with n, m <= 6, and the inner signal's transits
    do not coincide with the outer's more than ~2x chance (a re-detection of the same dips would coincide every time).
 T2 same star: for circular orbits T14 ~ P^(1/3) at fixed stellar density, so T_in(predicted) = T_out (P_in/P_out)^(1/3);
    the measured T_in must agree within 3 sigma (sigmas combined). A blend from another star generally breaks this.
 T3 room for both: separation >= 8 mutual Hill radii (masses from the Chen & Kipping 2017 radius-mass relation).
    Two planets on circular orbits are Hill-stable above 2 sqrt(3) = 3.5 (Gladman 1993); 8 is a conservative margin.
  python tools/multiplicity.py SID_A SID_B"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, json, sqlite3, itertools, numpy as np

def mass_earth(rp):   # Chen & Kipping 2017 inverted: Neptunian R = 0.808 M^0.589; Terran R = 1.008 M^0.279
    return 1.436 * rp ** 1.698 if rp > 1.23 else 0.97 * rp ** 3.58

def two_planet_tests(fa, fb, mstar=1.0, t_lo=1325.0, t_hi=3900.0):
    o, i = sorted([fa, fb], key=lambda x: -x["period"])
    ratio = o["period"] / i["period"]
    sr = ratio * np.hypot(o["period_err"] / o["period"], i["period_err"] / i["period"])
    near = min(((abs(ratio - n / m), n, m) for n, m in itertools.product(range(1, 7), range(1, 7))), key=lambda x: x[0])
    ti = i["epoch_btjd"] + i["period"] * np.arange(-400, 400); to = o["epoch_btjd"] + o["period"] * np.arange(-400, 400)
    ti = ti[(ti > t_lo) & (ti < t_hi)]; to = to[(to > t_lo) & (to < t_hi)]
    win = (o["duration_h"] + i["duration_h"]) / 48
    overlap = int(sum(np.any(np.abs(to - t) < win) for t in ti)); chance = len(ti) * len(to) * 2 * win / (t_hi - t_lo)
    t1 = near[0] > 5 * max(sr, 1e-9) and overlap <= max(2 * chance, 3)
    Tp = o["duration_h"] * (i["period"] / o["period"]) ** (1 / 3)
    sT = np.hypot(i["duration_err_h"], o["duration_err_h"] * (i["period"] / o["period"]) ** (1 / 3))
    t2 = abs(i["duration_h"] - Tp) <= 3 * sT
    mo, mi = mass_earth(o["rp_re"]) * 3.0e-6, mass_earth(i["rp_re"]) * 3.0e-6
    ao, ai = (mstar * (o["period"] / 365.25) ** 2) ** (1 / 3), (mstar * (i["period"] / 365.25) ** 2) ** (1 / 3)
    nh = (ao - ai) / ((ao + ai) / 2 * ((mo + mi) / (3 * mstar)) ** (1 / 3))
    t3 = nh >= 8
    return dict(passed=bool(t1 and t2 and t3), T1=dict(ok=bool(t1), ratio=round(ratio, 5), nearest=f"{near[1]}/{near[2]}",
                sigma_from_nearest=round(near[0] / max(sr, 1e-9)), overlaps=overlap, chance=round(chance, 1)),
                T2=dict(ok=bool(t2), measured_h=round(i["duration_h"], 2), predicted_h=round(Tp, 2),
                        sigma=round(abs(i["duration_h"] - Tp) / sT, 1)),
                T3=dict(ok=bool(t3), mutual_hill_radii=round(float(nh), 1)))

if __name__ == "__main__":
    c = sqlite3.connect(vpath("state/vic.db"), timeout=60)
    fs = [json.loads(c.execute("select fit from reviews where signal_id=?", (int(s),)).fetchone()[0]) for s in sys.argv[1:3]]
    print(json.dumps(two_planet_tests(*fs), indent=1))
