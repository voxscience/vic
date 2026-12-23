"""Provisional (pre-gate) checks for one signal with the dev code: difference image located by WCS (verify.run) and
stellar radius from Gaia DR3. Writes only to state/scratch/provisional_<sid>/; production records are not touched.
  python tools/provisional_check.py SID"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import sys, json, pathlib, sqlite3
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from vic import verify
from vic.review import gaia_star_params
sid = int(sys.argv[1])
c = sqlite3.connect(vpath("state/vic.db"), timeout=60)
tic, fit = c.execute("select tic, fit from reviews where signal_id=?", (sid,)).fetchone(); f = json.loads(fit)
ra, dec, sec, tmag = c.execute("select ra, dec, sectors, tmag from targets where tic=?", (tic,)).fetchone()
out = pathlib.Path(vpath("state/scratch")) / f"provisional_{sid}"; out.mkdir(parents=True, exist_ok=True)
g = gaia_star_params(ra, dec, tmag)
rp = f["rp_rs"] * g["rad"] * 109.1 if g else None
r = verify.run(tic, ra, dec, sec, f["period"], f["epoch_btjd"], f["duration_h"] / 24, f["depth_ppm"] / 1e6, 0.39, out)
res = dict(signal_id=sid, tic=tic, gaia=g, rp_re_corrected=rp,
           **{k: r.get(k) for k in ("diff_image", "diff_image_sectors_usable", "diff_image_mean_offset_arcsec",
                                    "diff_image_offset_err_arcsec", "diff_image_offset_sigma",
                                    "diff_image_sectors_peak_on_target", "diff_image_target_from", "diff_image_note")})
(out / "provisional.json").write_text(json.dumps(res, indent=1, default=str))
print(json.dumps(res, indent=1, default=str))
