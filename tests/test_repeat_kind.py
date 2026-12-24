"""Decision 0065: residual of an incomplete mask vs a second dip train at the same period."""
from vic.analyze import repeat_kind

PREV = dict(period=3.80275, t0=2457000.0 + 1500.10, dur_h=3.0)


def test_same_phase_is_residual():
    assert repeat_kind(3.80777, 1500.12 + 3 * 3.80275, 3 / 24, PREV)[0] == "residual"


def test_secondary_at_half_phase_is_second_dip():
    k, ph = repeat_kind(3.80275, 1500.10 + 0.5 * 3.80275, 3 / 24, PREV)
    assert k == "second_dip" and abs(abs(ph) - 0.5) < 1e-6


def test_double_period_on_same_epochs_is_residual():
    assert repeat_kind(2 * 3.80275, 1500.10 + 3.80275, 3 / 24, PREV)[0] == "residual"


def test_half_period_is_second_dip():
    assert repeat_kind(3.80275 / 2, 1500.10, 3 / 24, PREV)[0] == "second_dip"
