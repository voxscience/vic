"""Difference image per transit (fixed 2026-12-23): pointing that shifts between transits must not create an off-target signal."""
import io, numpy as np
from astropy.io import fits
from vic import verify


def _blob(shift_px=0.2, P=4.0, t0=1.0, T14=0.15, depth=4e-3, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(0, 27, 2 / 1440); n = len(t); ny = nx = 11
    yy, xx = np.indices((ny, nx))
    ep = np.round((t - t0) / P); inn = np.abs(t - t0 - ep * P) < T14 / 2
    cx = 5.0 + shift_px * ep                              # pointing steps between transits, steady within one
    F = np.empty((n, ny, nx))
    for i in range(n):
        star = 2e4 * np.exp(-((xx - cx[i]) ** 2 + (yy - 5.0) ** 2) / (2 * 0.8 ** 2))
        F[i] = star * (1 - depth * inn[i]) + 50 + rng.normal(0, 8, (ny, nx))
    q = np.zeros(n, int)                                  # data gaps: most out-of-transit cadences near the first transits lost
    oot = (np.abs(t - t0 - ep * P) > 0.75 * T14) & (ep < 3); q[oot & (rng.random(n) < 0.9)] = 1
    cols = fits.ColDefs([fits.Column("TIME", "D", array=t), fits.Column("FLUX", f"{ny*nx}E", dim=f"({nx},{ny})", array=F.astype("f4")),
                         fits.Column("QUALITY", "J", array=q)])
    b = io.BytesIO(); fits.HDUList([fits.PrimaryHDU(), fits.BinTableHDU.from_columns(cols), fits.ImageHDU(np.zeros((ny, nx), int))]).writeto(b)
    return b.getvalue(), P, t0, T14


def test_pointing_shift_between_transits_stays_on_target():
    blob, P, t0, T14 = _blob()
    o = verify.diff_image(blob, P, t0, T14)
    assert o["offset_px"] * 21 < 5 and o["snr"] > 10 and o["peak_on_target"], (o["offset_px"] * 21, o["snr"])
