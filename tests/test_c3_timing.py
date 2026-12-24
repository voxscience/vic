"""C3: the O-C timing fit stays quiet on a strictly periodic transit and catches a 10-minute sinusoidal TTV."""
import sys, pathlib, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import c3_check as C


def _lc(ttv_min, P=3.0, D=0.12, depth=3e-3, noise=8e-4, n=20, seed=3):
    rng = np.random.default_rng(seed); t = np.arange(1500.0, 1500.0 + n * P, 10 / 1440); r = np.zeros_like(t)
    for e in range(n + 1):
        tc = 1500.5 + e * P + ttv_min / 1440 * np.sin(2 * np.pi * e / 7)
        r -= depth * C.trap(t - tc, D, 0.2 * D / 2)
    return t, r + noise * rng.standard_normal(len(t)), np.full(len(t), 1 / noise ** 2)


def _p(tr):
    oc = np.array([x["oc_min"] for x in tr]); s = np.array([x["oc_err_min"] for x in tr]); e = np.array([x["epoch"] for x in tr])
    A = np.vstack([np.ones(len(e)), e]).T; W = 1 / s ** 2
    c = np.linalg.lstsq(A * np.sqrt(W)[:, None], oc * np.sqrt(W), rcond=None)[0]
    from scipy import stats
    return stats.chi2.sf(np.sum((oc - A @ c) ** 2 * W), len(e) - 2)


def test_no_ttv_is_quiet():
    o = C.oc_test(C.transit_times(*_lc(0.0), 3.0, 1500.5, 0.12)); assert o["testable"] and o["p_constant_period"] > 0.01, o


def test_ttv_is_caught():
    o = C.oc_test(C.transit_times(*_lc(10.0), 3.0, 1500.5, 0.12)); assert o["testable"] and o["p_constant_period"] < 1e-3, o


def test_low_snr_is_untested_not_failed():
    """Per-transit SNR ~3 (like the 7 leading candidates): timings are not Gaussian; the test must report untested."""
    o = C.oc_test(C.transit_times(*_lc(0.0, depth=6e-4), 3.0, 1500.5, 0.12)); assert not o["testable"], o
