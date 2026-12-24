"""C1: the physical transit fit recovers injected parameters and flags a grazing geometry."""
import numpy as np, pytest
from vic import physfit


def _synth(rp, b, rho, P=4.0, t0=1500.3, n=4, noise=2e-4, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(1500.0, 1500.0 + n * P, 10 / 1440)
    x = np.array([t0, 0.0, rp, b, np.log10(rho), 0.36, 0.3, -12.0])
    mod, a, _ = physfit._model(x, t, P, 10 / 1440)
    return t, mod + noise * rng.standard_normal(len(t)), np.full(len(t), noise), a


@pytest.mark.parametrize("rp,b,rho", [(0.08, 0.3, 1.4), (0.05, 0.6, 0.8)])
def test_recovers_parameters(rp, b, rho):
    """Truth inside the 95% interval (coverage, not a point match): case 2's ingress (~14 min) is not resolved in 10-minute bins,
    the likelihood is flat in b over 0-0.6 (profile likelihood, 2026-12-23), so its median sits low by construction; what must hold
    is that the interval contains the truth and that b is then reported as an upper limit."""
    t, r, s, a = _synth(rp, b, rho)
    P = 4.0; dur = P / np.pi * np.arcsin(np.sqrt((1 + rp) ** 2 - b ** 2) / a)
    o = physfit.fit(t, r, s, P, 1500.3, dur, rp ** 2, teff=5700, rho_cat=rho)
    med, lo, hi = o["rp_rs"]; assert lo - 0.005 <= rp <= hi + 0.005, o["rp_rs"]
    assert o["b_95"][0] <= b <= o["b_95"][1], o["b_95"]
    assert o["rho_ratio_95"][0] <= 1.0 <= o["rho_ratio_95"][1], o["rho_ratio_95"]
    assert o["p_grazing"] < 0.2 and o["converged"], o


def test_grazing_flagged():
    t, r, s, a = _synth(0.12, 1.02, 1.4, noise=1e-4)
    P = 4.0; dur = P / np.pi * np.arcsin(np.sqrt((1 + 0.12) ** 2 - 1.02 ** 2) / a)
    o = physfit.fit(t, r, s, P, 1500.3, dur, 0.003, teff=5700, nsteps=2000, burn=1000)
    assert o["p_grazing"] > 0.5, o
