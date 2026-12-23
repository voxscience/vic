"""Decision 0038: the review rejects dips longer than 30% of the orbit."""
from vic import config, review

def test_limit():
    assert review.too_long(0.31 * 24, 1.0) == "dip lasts 31% of the orbit"
    assert review.too_long(0.29 * 24, 1.0) is None and review.too_long(7.26, 25.629) is None      # TIC 29778632 (GOLD)

def test_switch_is_on():
    assert config.SWITCHES["duration_cut"] is True
