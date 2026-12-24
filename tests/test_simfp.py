"""Simulated eclipsing binaries (decision 0063) have the features each vetting test is meant to catch."""
import numpy as np, pytest
from vic import simfp

def _lc(days=54, sectors=2):
    t = np.arange(0, days, 2 / 1440); return dict(t=t, f=np.ones_like(t), e=np.full_like(t, 1e-4),
        sector=np.repeat(np.arange(1, sectors + 1), int(np.ceil(len(t) / sectors)))[:len(t)], q=np.zeros(len(t), int))

def _fold(lc, P, t0, phase, w=0.01):
    ph = ((lc["t"] - (t0 - 2457000)) / P) % 1
    return 1 - lc["f"][np.abs(((ph - phase) + 0.5) % 1 - 0.5) < w].min()

@pytest.mark.parametrize("tic", [1, 2, 3, 4])
def test_secondary_is_at_half_phase_with_the_drawn_ratio(tic):
    out, p = simfp.inject_eb(_lc(), 1.0, 5800, tic, "eb_secondary")
    d1, d2 = _fold(out, p["period"], p["t0"], 0), _fold(out, p["period"], p["t0"], 0.5)
    assert d1 == pytest.approx(p["depth_ppm"] / 1e6, rel=0.05) and d2 / d1 == pytest.approx(p["depth_ratio"], rel=0.1)

@pytest.mark.parametrize("tic", [1, 2, 3])
def test_oddeven_alternates(tic):
    out, p = simfp.inject_eb(_lc(), 1.0, 5800, tic, "eb_oddeven")
    P2 = p["true_period"]; d_odd, d_even = _fold(out, P2, p["t0"], 0), _fold(out, P2, p["t0"], 0.5)
    assert d_even / d_odd == pytest.approx(p["depth_ratio"], rel=0.1)

def test_grazing_is_v_shaped_and_deterministic():
    a, p = simfp.inject_eb(_lc(), 1.0, 5800, 7, "eb_grazing"); b, q = simfp.inject_eb(_lc(), 1.0, 5800, 7, "eb_grazing")
    assert p == q and np.array_equal(a["f"], b["f"]) and p["b"] > 1 - p["rp_rs"]
    def flat(m): d = 1 - m.min(); return np.sum(m < 1 - 0.95 * d) / np.sum(m < 1 - 0.05 * d)
    central = simfp._shape(_lc()["t"], _lc()["sector"], 1.0, p["period"], p["rp_rs"], 15.0, 0.0, (0.4, 0.25))
    assert flat(a["f"]) < 0.5 * flat(central)                   # far less flat-bottomed than a central transit
