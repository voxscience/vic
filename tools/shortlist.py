import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sqlite3, json
c = sqlite3.connect(vpath("state/vic.db"))
for tic, st, fit, pkg in c.execute("select tic,status,fit,package from reviews where status in ('SHORTLIST','UPDATE','CAUTION') order by status desc, score desc"):
    f = json.loads(fit)
    print(st, tic, f"P={f['period']:.4f}+/-{f['period_err']:.5f} depth={f['depth_ppm']:.0f}+/-{f['depth_err_ppm']:.0f} "
          f"T14={f['duration_h']:.2f}h Rp={f['rp_re']:.2f} sig={f['depth_snr']:.1f} R*={f['rstar']} Teff={f['teff']} Tmag={f['tmag']} "
          f"sectors={len(f['sectors'])} known={f['known_on_star']} rho={f['rho_ratio']:.2g} p_sec={f['sector_consistency_p']:.2g}")
    print("   ", pkg)
