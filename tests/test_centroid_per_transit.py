"""Decision 0076: per-transit centroid shifts with an empirical error. Red-noise centroid drift must not flag a flux-only transit;
a real in-transit centroid shift must still be flagged."""
import numpy as np
from vic import vet, config


def _lc(shift=0.0, drift=0.0, seed=3, P=5.0, D=0.25, depth=2e-3):
    rng = np.random.default_rng(seed)
    t = np.arange(0, 54, 10 / 1440); n = len(t)
    inn = np.abs(((t - 1.0) / P + 0.5) % 1 - 0.5) * P < D / 2
    r = 3e-4 * rng.standard_normal(n) - depth * inn
    walk = np.cumsum(rng.standard_normal(n)) * drift          # slow pointing drift (red noise)
    cx = 2e-3 * rng.standard_normal(n) + walk + shift * inn
    cy = 2e-3 * rng.standard_normal(n) + np.cumsum(rng.standard_normal(n)) * drift
    return dict(t=t, r=r, sig=np.full(n, 3e-4), cx=cx, cy=cy, sector=np.where(t < 27, 1, 2)), P, 1.0, D


def _cen(d, P, t0, D, on, mp):
    mp.setitem(config.SWITCHES, "centroid_per_transit", on)
    return vet.vet(d, P, t0, D, 1.0, 1.0, [])["centroid_sig"]


def test_drift_does_not_flag_flux_only_transit(monkeypatch):
    d, P, t0, D = _lc(drift=4e-4)
    assert _cen(d, P, t0, D, True, monkeypatch) < 5


def test_real_shift_is_flagged(monkeypatch):
    d, P, t0, D = _lc(shift=0.02)
    assert _cen(d, P, t0, D, True, monkeypatch) > 5
