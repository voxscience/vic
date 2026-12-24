"""Decision 0077: three-outcome difference-image rule with a 2.5-arcsec systematic floor."""
from vic.verify import diff_verdict

S = lambda dx, dy, snr, peak=True: dict(dx_px=dx, dy_px=dy, diff_snr=snr, peak_on_target=peak)


def test_small_offset_on_target():          # TIC 53750200-like: ~2.5", 3 sigma without floor -> on target with the floor
    assert diff_verdict([S(0.10, 0.06, 15), S(0.12, 0.05, 14), S(0.11, 0.04, 12)])["verdict"] == "on_target"


def test_large_consistent_offset_off_target():
    assert diff_verdict([S(0.9, 0.1, 20), S(1.0, 0.2, 18), S(0.8, 0.0, 25)])["verdict"] == "off_target"


def test_large_but_incoherent_offset_not_off_target():
    assert diff_verdict([S(0.9, 0.0, 20), S(-0.9, 0.0, 20)])["verdict"] == "on_target"


def test_inconclusive_cases():
    assert diff_verdict([S(1.0, 0, 20)], tmag=6.9)["verdict"] == "inconclusive"         # saturated
    assert diff_verdict([S(1.0, 0, 9)])["verdict"] == "inconclusive"                     # one weak sector
    assert diff_verdict([S(1.0, 0, 16)])["verdict"] == "off_target"                      # one strong sector suffices


def test_resolved_offset_off_target():          # source 2+ px away: little signal at the target, strong peak elsewhere
    d = [dict(dx_px=0.3, dy_px=0.1, diff_snr=2, peak_on_target=False, snr_peak=12, peak_dist_px=2.4) for _ in range(3)]
    assert diff_verdict(d)["verdict"] == "off_target"
