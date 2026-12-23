"""Decision 0043: the faster refine must return exactly what the v3 refine returns."""
import numpy as np
from vic.vet import refine, refine_reference


def lc(seed, n=20000, P=3.7, depth=8e-4, dur=0.12, gaps=True):
    g = np.random.default_rng(seed)
    t = np.sort(g.uniform(0, 54, n))
    if gaps: t = t[(t % 27) < 25]
    r = g.normal(0, 1e-3, len(t)) + 3e-4 * np.sin(t / 2.1)
    ph = ((t - 1.3) / P + 0.5) % 1 - 0.5
    r[np.abs(ph * P) < dur / 2] -= depth
    w = np.full(len(t), 1e6) * g.uniform(0.5, 1.5, len(t))
    return t, r, w


def test_refine_identical():
    for seed in range(12):
        t, r, w = lc(seed, P=1.1 + seed * 0.9, depth=(seed % 4 + 1) * 2e-4)
        P0 = 1.1 + seed * 0.9; start = (P0 * (1 + 3e-4), 1.3 + 0.01, 0.12 * 0.9)
        assert refine(t, r, w, *start, 1.0) == refine_reference(t, r, w, *start, 1.0)


def test_refine_identical_noise_only():
    for seed in range(6):
        t, r, w = lc(100 + seed, depth=0)
        assert refine(t, r, w, 5.3, 2.0, 0.2, 1.0) == refine_reference(t, r, w, 5.3, 2.0, 0.2, 1.0)
