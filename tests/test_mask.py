import numpy as np
from vic import truth
from tests.test_core import fake_lc

def test_mask_known_raw_removes_only_in_transit_points():
    lc = fake_lc()
    known = [dict(period=5.0, epoch=2457000.0 + 1500.5, dur_h=3.0)]
    out = truth.mask_known_raw(lc, known)
    ph = ((out["t"] - 1500.5) / 5.0 + 0.5) % 1 - 0.5
    assert np.all(np.abs(ph) * 5.0 > 1.5 * 3.0 / 24 / 2 - 1e-9)
    assert 0.9 * len(lc["t"]) < len(out["t"]) < len(lc["t"])
    assert len(out["f"]) == len(out["t"]) == len(out["sector"])

def test_independent_scrambles_differ():
    lc = fake_lc(sectors=(1, 2, 3, 4, 5))
    a, b = truth.scramble(lc, 7, k=1), truth.scramble(lc, 7, k=2)
    assert not np.allclose(a["f"], b["f"])
