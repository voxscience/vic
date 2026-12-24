"""Decision 0064: harmonic prewhitening removes coherent variability and keeps transits."""
import numpy as np
from vic.prep import prewhiten


def _b(amp=0.01, prot=0.8, depth=2e-3, P=3.3, seed=2):
    rng = np.random.default_rng(seed); t = np.arange(0, 26, 10 / 1440); n = len(t)
    f = 1 + amp * np.sin(2 * np.pi * t / prot) + 0.3 * amp * np.sin(4 * np.pi * t / prot + 1) + rng.normal(0, 5e-4, n)
    intr = np.abs((((t - 1.1) / P + 0.5) % 1 - 0.5) * P) < 1.5 / 24
    f[intr] -= depth
    return dict(t=t, f=f, sector=np.full(n, 40)), intr


def test_removes_rotation_and_keeps_transit():
    b, intr = _b(); out = prewhiten(b)
    assert out["prewhiten"] and abs(out["prewhiten"][0]["freqs"][0] - 1 / 0.8) < 0.01
    r = out["f"] / np.median(out["f"]) - 1
    assert np.std(r[~intr]) < 8e-4                        # variability gone (white noise 5e-4)
    assert 1.6e-3 < -np.median(r[intr]) < 2.4e-3          # transit depth kept within 20%


def test_quiet_star_untouched():
    rng = np.random.default_rng(3); t = np.arange(0, 26, 10 / 1440)
    b = dict(t=t, f=1 + rng.normal(0, 5e-4, len(t)), sector=np.full(len(t), 40))
    out = prewhiten(b); assert out["prewhiten"] == [] and np.allclose(out["f"], b["f"])


def test_short_period_transit_kept():
    for P, depth in ((0.5, 3e-3), (0.5, 1e-2)):
        b, intr = _b(P=P, depth=depth); r = prewhiten(b)["f"]; r = r / np.median(r) - 1
        assert -np.median(r[intr]) > 0.85 * depth                # comb guard: the dip train is not removed


def test_eclipse_train_protected():
    b, intr = _b(P=2.1, depth=0.05); out = prewhiten(b); r = out["f"] / np.median(out["f"]) - 1
    assert out["prewhiten"][0]["protected"] and -np.median(r[intr]) > 0.95 * 0.05
