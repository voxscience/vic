"""Phase 1 batch: peak recording, glitch geometry, package formats."""
import numpy as np
from astropy.io import fits
from astropy.table import Table
from vic import truth, glitch, formats
from vic.rank import cameras_geom, ffi_sectors_geom

def test_peak_fields_alias_match():
    p = dict(period=10.0)
    assert truth.peak_fields(p, dict(period=10.05, snr=8, sde=6))["peak_match"] == 1
    assert truth.peak_fields(p, dict(period=5.02, snr=8, sde=6))["peak_match"] == 1      # half-period alias
    assert truth.peak_fields(p, dict(period=13.0, snr=8, sde=6))["peak_match"] == 0
    assert truth.peak_fields(p, None)["peak_snr"] is None

def test_glitch_times():
    t = glitch._times("periodic", 2.0, 0.0, 1.0, 7.0)
    assert np.allclose(t, [2, 4, 6])
    assert len(glitch._times("single", None, 5.0, 1.0, 7.0)) == 1
    assert len(glitch._times("single", None, 9.0, 1.0, 7.0)) == 0

def test_cameras_agree_with_footprint():
    rng = np.random.default_rng(1)
    ra, dec = rng.uniform(0, 360, 500), rng.uniform(-90, 90, 500)
    secs = [1, 14, 40, 60]
    cam = cameras_geom(ra, dec, secs); hit = ffi_sectors_geom(ra, dec, secs)
    assert ((cam > 0) == hit).all()
    assert set(np.unique(cam)) <= {0, 1, 2, 3, 4}

def test_fits_and_ecsv_roundtrip(tmp_path):
    f = dict(period=17.39, period_err=1e-4, epoch_bjd=2459000.5, epoch_err=1e-3, depth_ppm=500.0, depth_err_ppm=40.0,
             duration_h=4.0, duration_err_h=0.2, rp_re=2.5, rp_rs=0.02, rstar=1.1, teff=5800, ra=10.0, dec=-20.0)
    p = tmp_path / "lc.fits"
    formats.lightcurve_fits(p, 123, f, [2459000.4, 2459000.5], [10.0, -480.0], [30.0, 30.0], [5, 5], [-2.4, 0.0])
    with fits.open(p, checksum=True) as h:
        hd = h[1].header
        assert hd["TIMESYS"] == "TDB" and hd["BJDREFI"] == 2457000 and hd["TICID"] == 123
        assert hd["DISPOSIT"] == "candidate" and "LICENSE" in hd
        assert np.isclose(h[1].data["TIME"][0], 2000.4)
    formats.ecsv(tmp_path / "t.ecsv", [dict(a=1, b=2.0)], meta=dict(tic=123))
    t = Table.read(tmp_path / "t.ecsv", format="ascii.ecsv")
    assert t.meta["tic"] == 123 and t["b"][0] == 2.0
