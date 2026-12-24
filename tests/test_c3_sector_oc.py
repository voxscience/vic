"""Trust test C3: per-sector mid-times make an O-C test possible where single transits are too weak (per-transit SNR ~5)."""
import sys, pathlib, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import c3_check as C


def test_sector_timing_recovers_a_shift():
    rng = np.random.default_rng(1); P, t0, D = 3.0, 1.0, 0.12
    t = np.arange(0, 81, 10 / 1440); sec = (t // 27).astype(int); shift = np.where(sec == 1, 10 / 1440, 0.0)
    x = ((t - t0 - shift) / P + 0.5) % 1 - 0.5
    r = -6e-4 * C.trap(x * P, D, 0.1 * D) + 4e-4 * rng.standard_normal(len(t)); w = np.full(len(t), 1 / 4e-4 ** 2)
    g = {z["group"]: z for z in C.group_times(t, r, w, P, t0, D, sec)}
    assert abs(g[1]["oc_min"] - g[0]["oc_min"] - 10) < 3 * np.hypot(g[1]["oc_err_min"], g[0]["oc_err_min"])
    assert C.oc_test(list(g.values()))["testable"]


def test_snr_groups_reach_threshold():
    rng = np.random.default_rng(2); P, t0, D = 3.0, 1.0, 0.12
    t = np.arange(0, 120, 10 / 1440); x = ((t - t0) / P + 0.5) % 1 - 0.5
    r = -4e-4 * C.trap(x * P, D, 0.1 * D) + 4e-4 * rng.standard_normal(len(t)); w = np.full(len(t), 1 / 4e-4 ** 2)
    lab = C.snr_groups(t, r, w, P, t0, D); m = lab >= 0
    g = C.group_times(t[m], r[m], w[m], P, t0, D, lab[m])
    assert len(g) >= 3 and np.median([z["snr_fixed"] for z in g]) >= 8
    assert C.oc_test(g)["testable"]
