"""Trust test A1: loss causes are specific and numeric (vic/loss_cause.py)."""
import numpy as np
from vic import loss_cause as L


def _lc(P=3.0, depth=2e-3, n=8000, noise=1e-3, seed=1):
    rng = np.random.default_rng(seed); t = np.sort(rng.uniform(0, 27, n)); r = rng.normal(0, noise, n)
    r[np.abs((((t - 1.0) / P + 0.5) % 1 - 0.5) * P) < 1.5 / 24] -= depth
    return dict(t=t, r=r, sig=np.full(n, noise))


def test_scan_recovers_injected_box():
    d = _lc(); b = L.scan(d["t"], d["r"], 1 / d["sig"] ** 2, 3.0)
    assert b["snr"] > 20 and abs(b["depth_ppm"] - 2000) < 400 and b["n_transits"] >= 8


def test_scan_wrong_period_is_weak():
    d = _lc(); assert L.scan(d["t"], d["r"], 1 / d["sig"] ** 2, 4.37)["snr"] < 8


def test_not_found_too_few_transits():
    d = _lc(P=20.0); k = L.cause(d, [], 20.0, 9.0, 10.0)
    assert not k["found"] and "transit" in k["cause"] and "required" in k["cause"]


def test_found_names_failing_limit(monkeypatch):
    monkeypatch.setitem(L.SWITCHES, "pink_sde_gate", True); monkeypatch.setitem(L.SWITCHES, "leo_fa_gate_0085", False)
    s = dict(kind="periodic", period=3.0, verdict="WEAK", snr=12.0, snr_pink=9.5, sde=11.0, dur_h=3.0, flags="")
    k = L.cause(_lc(), [s], 3.0, 9.0, 10.0)
    assert k["cause"].startswith("below CANDIDATE limit") and "red-noise SNR 9.5" in k["cause"]


def test_alias_and_self_demotion():
    a = dict(kind="periodic", period=1.5, verdict="CANDIDATE", flags="")
    assert "P/2 alias" in L.cause(_lc(), [a], 3.0, 9.0, 10.0)["cause"]
    s = dict(kind="periodic", period=3.0, verdict="WEAK", flags="", demoted_by="repeat-of-earlier-signal: P=3.00001 d found again after masking, on the same transits (phase +0.001): mask residual")
    assert L.cause(_lc(), [s], 3.0, 9.0, 10.0)["cause"].startswith("self-demotion")
    s2 = dict(s, demoted_by="repeat-of-earlier-signal: P=3.00001 d found again after masking, at phase -0.473 of the earlier signal: second dip train (binary evidence)")
    assert L.cause(_lc(), [s2], 3.0, 9.0, 10.0)["cause"].startswith("second dip train")
