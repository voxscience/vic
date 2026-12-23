"""Phase 2: adaptive biweight detrending (decision 0006)."""
import numpy as np
from vic.prep import t14_max_d, adaptive_window, choose_window, detrend

def test_t14_sun_earth():
    assert abs(t14_max_d(1.0, 365.25) * 24 - 13.0) < 0.6        # Earth across the Sun: ~13 h

def test_window_cap_scales_with_density():
    w_lowdens, w_sun, w_mdwarf = adaptive_window(0.05, 700, 100), adaptive_window(1.0, 700, 100), adaptive_window(15.0, 700, 100)
    assert w_lowdens > w_sun > w_mdwarf
    assert 0.5 <= w_mdwarf and w_lowdens <= 2.5
    assert abs(w_sun - 1.06) < 0.1                               # ~3 x 8.5 h for a Sun-like star at P = 100 d

def _lc(depth, dur_d, amp, per, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(0, 27, 10 / 1440)
    f = 1 + amp * np.sin(2 * np.pi * t / per) + 2e-4 * rng.standard_normal(len(t))
    for tc in (6.5, 19.5):
        f[np.abs(t - tc) < dur_d / 2] -= depth
    return dict(t=t, f=f, n=np.ones(len(t)), cx=np.zeros(len(t)), cy=np.zeros(len(t)), sector=np.full(len(t), 1))

def _kept(d, dur_d):
    intr = np.min(np.abs(d["t"][:, None] - np.array([6.5, 19.5])[None]), axis=1) < dur_d * 0.3
    return -np.mean(d["r"][intr]) / 1e-3

def test_quiet_star_long_transit():
    b = _lc(1e-3, 0.55, 0.0, 6)                                  # 13-h transit, quiet star
    w, _ = choose_window(b, 2.5)
    assert w == 2.5                                              # no variability: take the full cap
    assert _kept(detrend(b, "biweight", w), 0.55) > 0.9
    assert _kept(detrend(b, "median", 1.0), 0.55) < 0.5          # the v1 filter loses most of it

def test_fast_variable_star_gets_short_window():
    b = _lc(1e-3, 0.17, 3e-3, 2)                                 # 0.3% variability every 2 d
    w, mads = choose_window(b, 2.5)
    assert w <= 0.75 and max(mads) > w                           # it tried a longer window and rejected it

def test_detrend_records_method():
    assert detrend(_lc(1e-3, 0.2, 0, 6), "biweight", 1.5)["detrend"] == ("biweight", 1.5)
