"""Decision 0081: odd/even and secondary use red-noise-inflated errors and a look-elsewhere-corrected secondary threshold.
Red noise alone must not create an odd/even or secondary flag; a real eclipsing binary (unequal eclipses, deep secondary) still must."""
import numpy as np
from vic import vet, config


def _lc(red=0.0, oe=0.0, sec=0.0, seed=5, P=4.0, D=0.15, depth=2e-3):
    rng = np.random.default_rng(seed); t = np.arange(0, 54, 10 / 1440); n = len(t)
    ep = np.round((t - 1.0) / P); inn = np.abs(t - 1.0 - ep * P) < D / 2
    s2 = np.abs(((t - 1.0) / P) % 1 - 0.5) * P < D / 2
    k = np.ones(n); k[(ep % 2 == 1)] = 1 + oe
    walk = np.convolve(rng.standard_normal(n), np.ones(30) / 30, "same") * red       # correlated noise on ~5 h
    r = 3e-4 * rng.standard_normal(n) + walk - depth * k * inn - sec * s2
    return dict(t=t, r=r, sig=np.full(n, 3e-4), cx=np.zeros(n), cy=np.zeros(n), sector=np.where(t < 27, 1, 2)), P, 1.0, D


def _flags(d, P, t0, D, mp, on=True):
    mp.setitem(config.SWITCHES, "flags_red_noise", on); return vet.vet(d, P, t0, D, 1.0, 1.0, [])["flags"]


def test_red_noise_alone_no_flags(monkeypatch):
    d, P, t0, D = _lc(red=2.5e-3)
    f = _flags(d, P, t0, D, monkeypatch)
    assert "odd/even" not in f and "secondary" not in f, f


def test_binary_still_flagged(monkeypatch):
    d, P, t0, D = _lc(oe=0.6, sec=8e-4)
    f = _flags(d, P, t0, D, monkeypatch)
    assert "odd/even" in f and "secondary" in f, f
