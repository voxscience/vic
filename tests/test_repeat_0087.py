"""Decision 0087: repeat-of-earlier-signal demotes only a second dip train that a planet's occultation cannot explain."""
from vic import analyze


def test_occultation_albedo():
    prev = dict(period=3.0, depth_ppm=10000.0)              # hot Jupiter, 1% deep, Sun-like star
    a_rs = 215.032 * ((3.0 / 365.25) ** 2) ** (1 / 3)       # ~8.7
    ag = analyze.occultation_albedo(prev, 100.0, 1.0)       # 100 ppm "second dip": Ag ~ 0.76 -> a planet can do this
    assert abs(ag - 100 * a_rs ** 2 / 10000) < 1e-9 and ag < 1
    assert analyze.occultation_albedo(prev, 5000.0, 1.0) > 1   # half-depth secondary: binary
    assert analyze.occultation_albedo(prev, 100.0, None) is None and analyze.occultation_albedo(dict(period=3.0), 100.0, 1.0) is None


def test_0087b_two_dips_per_orbit_and_albedo_with_error():
    from vic.analyze import _not_binary_evidence
    prev = dict(period=4.4247)
    # TOI-1408 case: train at P/2, phase -0.233 -> dips at -0.233 and +0.267, neither under the primary: not binary evidence
    assert _not_binary_evidence(2.21325, prev, -0.233, 2.03, dict(snr=10))
    # TOI-1912 case: train at P/2 with one dip under the primary (phase -0.4935 -> +0.0065): a secondary-like dip; Ag 1.92 at
    # SNR 5 -> 1.92 * (1 - 0.4) = 1.15 > 1: still binary evidence
    assert not _not_binary_evidence(2.6978, dict(period=5.40534), -0.4935, 1.92, dict(snr=5))
    # same, but low SNR makes Ag consistent with <= 1 at 2 sigma
    assert _not_binary_evidence(2.6978, dict(period=5.40534), -0.4935, 1.92, dict(snr=3))
    # no albedo -> evidence stays
    assert not _not_binary_evidence(4.4247, prev, 0.48, None, dict(snr=20))
