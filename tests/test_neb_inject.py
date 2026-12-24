"""Decision 0077 pixel-level NEB injection: a source 2 px away is called off target; at 0 px it stays on target."""
import io, sys, pathlib, numpy as np
from astropy.io import fits
from astropy.wcs import WCS
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import neb_inject
from vic.verify import diff_image, diff_verdict


def _tpf(seed=1):
    rng = np.random.default_rng(seed); t = np.arange(0, 27, 2 / 1440); ny = nx = 11; yy, xx = np.indices((ny, nx))
    star = 2e4 * np.exp(-((xx - 5.0) ** 2 + (yy - 5.0) ** 2) / (2 * 0.8 ** 2))
    F = (star + 50 + rng.normal(0, 8, (len(t), ny, nx))).astype("f4")
    w = WCS(naxis=2); w.wcs.crpix = [6, 6]; w.wcs.crval = [100.0, 20.0]; w.wcs.cdelt = [-21 / 3600, 21 / 3600]; w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    ph = fits.PrimaryHDU(); ph.header["RA_OBJ"] = 100.0; ph.header["DEC_OBJ"] = 20.0
    cols = fits.ColDefs([fits.Column("TIME", "D", array=t), fits.Column("FLUX", f"{ny*nx}E", dim=f"({nx},{ny})", array=F),
                         fits.Column("QUALITY", "J", array=np.zeros(len(t), int))])
    b = io.BytesIO(); fits.HDUList([ph, fits.BinTableHDU.from_columns(cols), fits.ImageHDU(np.zeros((ny, nx), int), header=w.to_header())]).writeto(b)
    return b.getvalue()


def _verdict(sep):
    nb, _ = neb_inject.inject(_tpf(), 3.0, 1.0, 0.12, sep, 0.7, 15.0)
    o = diff_image(nb, 3.0, 1.0, 0.12)
    return diff_verdict([dict(dx_px=o["dx"], dy_px=o["dy"], diff_snr=o["snr"], peak_on_target=o["peak_on_target"],
                              snr_peak=o["snr_peak"], peak_dist_px=o["peak_dist_px"])] * 2)["verdict"]


def test_far_source_off_target():
    assert _verdict(2.5) == "off_target"


def test_on_target_source_on_target():
    assert _verdict(0.0) == "on_target"


def _v2(sep, snr=15.0):
    from vic.verify import diff_verdict_v2
    nb, _ = neb_inject.inject(_tpf(), 3.0, 1.0, 0.12, sep, 0.7, snr)
    o = diff_image(nb, 3.0, 1.0, 0.12)
    s = dict(dx_px=o["dx"], dy_px=o["dy"], diff_snr=o["snr"], peak_on_target=o["peak_on_target"], snr_peak=o["snr_peak"],
             peak_dist_px=o["peak_dist_px"], dx_peak=o["dx_peak"], dy_peak=o["dy_peak"])
    return diff_verdict_v2([s, s])["verdict"]


def test_v2_one_pixel_source_off_target():           # 0077 amendment 5: 1-1.5 px sources were inconclusive under v1
    assert _v2(1.2) == "off_target"


def test_v2_on_target_stays_on_target():
    assert _v2(0.0) == "on_target"


def _v3(sep, snr=15.0):
    from vic.verify import diff_verdict_v3
    nb, _ = neb_inject.inject(_tpf(), 3.0, 1.0, 0.12, sep, 0.7, snr)
    o = diff_image(nb, 3.0, 1.0, 0.12)
    s = {k: o[k] for k in ("dx_src", "dy_src", "snr_src", "dx_oot", "dy_oot")}
    return diff_verdict_v3([s, s])["verdict"]


def test_v3_source_off_and_on():
    assert _v3(1.5) == "off_target" and _v3(0.0) == "on_target"


def _ap(sep):
    from vic.verify import aperture_verdict
    nb, _ = neb_inject.inject(_tpf(), 3.0, 1.0, 0.12, sep, 0.7, 15.0)
    o = diff_image(nb, 3.0, 1.0, 0.12)
    return aperture_verdict([dict(ap_small=list(o["ap_depths"][:, 0]), ap_large=list(o["ap_depths"][:, 3]))])["verdict"]


def test_aperture_depth_grows_off_target_only():
    assert _ap(2.0) == "grows" and _ap(0.0) == "flat"


def test_sky_frame_combination_keeps_a_neighbour_seen_from_rotated_pixel_axes():
    """A neighbour fixed on the sky appears in different pixel directions in sectors on different cameras; combined in pixel
    coordinates the offsets cancel, combined in the sky frame they add (0077 amendment 8)."""
    from vic.verify import diff_verdict_v3
    th = np.radians(90); R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    cd1 = (21 * np.eye(2)).tolist(); cd2 = (21 * R).tolist()          # second sector: pixel axes rotated 90 deg on the sky
    sky = np.array([1.2, 0.0])                                         # 1.2 px east
    p1 = np.linalg.solve(np.asarray(cd1) / 21, sky); p2 = np.linalg.solve(np.asarray(cd2) / 21, sky)
    S = lambda p, cd: dict(dx_src=p[0], dy_src=p[1], snr_src=15.0, dx_oot=0.0, dy_oot=0.0, cd=cd)
    assert diff_verdict_v3([S(p1, cd1), S(p2, cd2), S(p1, cd1), S(p2, cd2)])["verdict"] == "off_target"
