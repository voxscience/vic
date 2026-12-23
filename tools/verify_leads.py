import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, json, sqlite3, pathlib, numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from vic.verify import run
from vic.analyze import stellar
from vic.known import load, alias
c = sqlite3.connect(vpath("state/vic.db"))
known = load()
for tic in [int(x) for x in sys.argv[1:]]:
    fit, pkg = c.execute("select fit, package from reviews where tic=? and status in ('SHORTLIST','UPDATE','CAUTION')", (tic,)).fetchone()
    f = json.loads(fit)
    ra, dec, sec, rad, teff = c.execute("select ra,dec,sectors,rad,teff from targets where tic=?", (tic,)).fetchone()
    rho = stellar({}, dict(rad=rad, teff=teff))[1]
    mk = []
    for k in known.get(tic, []):     # mask every known object except one that is this same signal
        try: kp, ke, kd = float(k["period"]), float(k["epoch"]), float(k["dur_h"])
        except (TypeError, ValueError): continue
        if not np.isfinite(kp + ke) or alias(f["period"], kp, tol=0.01) is not None: continue
        if "--keep" in sys.argv and k["toi"] in sys.argv: continue
        mk.append(dict(label=k["toi"], period=kp, epoch=ke, dur_h=kd if np.isfinite(kd) else 3.0))
    r = run(tic, ra, dec, sec, f["period"], f["epoch_btjd"], f["duration_h"] / 24, f["depth_ppm"] / 1e6, rho, pathlib.Path(pkg), mk)
    print(f"\nTIC {tic} P={f['period']:.5f}  masked: {r['masked_known_objects']}")
    for k in ("PDCSAP_FLUX", "PDCSAP_FLUX_known_masked", "SAP_FLUX", "first_half", "second_half", "per_transit"):
        print(" ", k, r.get(k))
    print("  inverted max SNR", round(r["inverted_max_snr"], 1), "SDE", round(r["inverted_max_sde"], 1))
    print("  diff image:", {k: r.get(k) for k in ("diff_image_mean_offset_arcsec", "diff_image_offset_err_arcsec", "diff_image_offset_sigma",
                                                 "diff_image_sectors_peak_on_target", "diff_image_sectors_usable", "diff_image_note")})
    print("  input files with SHA-256:", len(r["input_files"]))
