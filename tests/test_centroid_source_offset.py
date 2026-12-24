"""Decision 0080: the centroid flag judges the implied source offset (shift x (1 - depth) / depth), not the shift's significance."""
from vic import vet, config
from test_centroid_per_transit import _lc


def _flags(d, P, t0, D, mp):
    mp.setitem(config.SWITCHES, "centroid_per_transit", True); mp.setitem(config.SWITCHES, "centroid_source_offset", True)
    return vet.vet(d, P, t0, D, 1.0, 10.0, [])


def test_deep_on_target_transit_with_small_shift_not_flagged(monkeypatch):
    # 2% deep transit, 0.002 px shift (contaminating light): significant shift, implied offset 0.1 px -> on target
    d, P, t0, D = _lc(shift=0.002, depth=0.02)
    v = _flags(d, P, t0, D, monkeypatch)
    assert v["centroid_sig"] > 5 and "centroid" not in v["flags"] and v["centroid_src_offset_px"] < 0.5


def test_shallow_transit_with_shift_flagged(monkeypatch):
    # 0.2% transit, 0.004 px shift: implied offset ~2 px -> off target
    d, P, t0, D = _lc(shift=0.004, depth=2e-3)
    v = _flags(d, P, t0, D, monkeypatch)
    assert "centroid" in v["flags"] and v["centroid_src_offset_px"] > 1
