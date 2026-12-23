"""Phase 1 switches (decisions 0012, 0013, 0015)."""
import numpy as np, pytest
from vic import analyze, config, deep, prep, vet

@pytest.fixture(autouse=True)
def switches_off(monkeypatch):          # a trial gate runs this suite with switches on
    for k in ("transit_safe_filter", "pink_snr_gate", "pink_sde_gate", "fpp_tier_only"): monkeypatch.setitem(config.SWITCHES, k, False)

def binned(days=26, sig=1e-4, seed=0):
    t = np.arange(0, days, 10 / 1440); t = t[(t < 12.5) | (t > 14)]
    return dict(t=t, f=1 + np.random.default_rng(seed).normal(0, sig, len(t)), n=np.full(len(t), 5), cx=np.zeros(len(t)), cy=np.zeros(len(t)), sector=np.ones(len(t)))

def test_filter_keeps_deep_transits_and_still_drops_glitches(monkeypatch):
    b = binned(); t = b["t"]; tr = np.abs((t - 3.1 + 2) % 4 - 2) < 0.08; b["f"][tr] -= 0.02
    g = [np.argmin(np.abs(t - x)) for x in (5.5, 8.6)]; b["f"][g] -= 0.02; ramp = t - 14 < 0.4; b["f"][ramp & (t > 13)] -= 0.02
    n = lambda d, m: int(np.isin(d["t"], t[m]).sum())
    old = prep.detrend(b); assert n(old, tr) == 0
    monkeypatch.setitem(config.SWITCHES, "transit_safe_filter", True); new = prep.detrend(b)
    inner = tr & (np.abs(t - 13) > 1.5); assert n(new, inner) == inner.sum() and not np.isin(t[g], new["t"]).any() and n(new, ramp & (t > 13)) == n(old, ramp & (t > 13))

def test_red_noise_lowers_the_snr_only_when_there_is_some():
    t = np.arange(0, 80, 10 / 1440); r = np.random.default_rng(1).normal(0, 1e-4, len(t)); w = np.full(len(t), 1e8)
    assert vet.red_noise(t, r, w, 5.0, 1.0, 0.125) < 1e-5
    wob = r + 1e-4 * np.sin(2 * np.pi * t / 0.7); assert 4e-5 < vet.red_noise(t, wob, w, 5.0, 1.0, 0.125) < 1e-4

def test_pink_gate_finds_a_strong_sparse_planet(monkeypatch):
    v = dict(snr=30.0, snr_pink=20.0, flags=[], known=None, depth_ppm=1, ntr=3, rp_re=2); t = np.arange(0, 30, 10 / 1440); z = np.zeros(len(t))
    d = dict(t=t, r=z.copy(), sig=np.full(len(t), 1e-4), sector=z + 1, cx=z, cy=z); n = len(t)
    monkeypatch.setattr(analyze, "search", lambda *a: dict(freq=np.array([.1, .2]), power=np.array([900., 1.]), nb=np.array([100, 100]), dur=np.array([2, 2]), start=np.array([1, 1]), tmean=15.))
    monkeypatch.setattr(analyze, "sde", lambda p: (np.sqrt(p), np.array([5.0, 0.0]))); monkeypatch.setattr(analyze, "vet", lambda *a: dict(v)); monkeypatch.setattr(analyze, "refine", lambda *a: (10.0, 5.0, 0.1))
    monkeypatch.setattr(analyze, "MAX_SIGNALS", 1)   # the fake search returns the same peak again, which would demote the first
    go = lambda: [s["verdict"] for s in analyze.analyze(1, d, {}, {}, [])[1] if s["kind"] == "periodic"][:1]
    assert go() == []; monkeypatch.setitem(config.SWITCHES, "pink_snr_gate", True); assert go() == ["CANDIDATE"]

def test_candidate_rules(monkeypatch):
    f = analyze.strong_enough; assert f(9, 1, 10) and not f(50, 50, 9.9)
    monkeypatch.setitem(config.SWITCHES, "pink_sde_gate", True); assert f(20, 31, 2) and f(12, 10.6, 8) and not f(12, 10.6, 7.9) and not f(40, 10.4, 20)
    assert f(20, 31, 2, 0.15) and not f(20, 31, 20, 0.16)          # a dip that fills more of the orbit is no transit

def test_fpp_tier_only(monkeypatch):
    assert deep.final_status([], dict(FPP="timed out")) == "INCOMPLETE"
    monkeypatch.setitem(config.SWITCHES, "fpp_tier_only", True)
    assert deep.final_status([], dict(FPP="timed out")) == "STRONG" and deep.final_status(["offset"], {}) == "DEMOTED" and deep.final_status([], dict(prior_reports=[1])) == "CHECK_PRIOR"
