"""Phase 5 switches (decisions 0028-0031). Synthetic light curves; no network."""
import numpy as np, pytest
from vic import analyze as A, config, gaia_dr4 as G, review
from test_v3_phase3 import star, ROW
SPAN = ((0, 27), (60, 87), (120, 147), (380, 407))

def run(lc): d = A.prepare(lc, ROW); return A.analyze(1, d, {}, ROW, [])[1]

@pytest.mark.gpu
def test_duo(monkeypatch):
    # the duo track (0030) takes pairs the periodic search leaves; v5 (0094) lets a strong pair (red-noise SNR >= 10) through the
    # periodic search instead, so this test of the duo machinery runs with the v1 transit-count flag
    monkeypatch.setitem(config.SWITCHES, "flags_v5_0094", False)
    lc = star(P=52.0, t0=10.0, D=6 / 24, depth=4e-3, span=SPAN)       # transits in the data at 10 and 62 only
    assert not [s for s in run(lc) if s["kind"] == "duo"]             # off by default
    monkeypatch.setitem(config.SWITCHES, "duotransit", True); s = [x for x in run(lc) if x["kind"] == "duo"]
    assert len(s) == 1 and s[0]["verdict"] == "DUO" and abs(s[0]["period"] - 52) < 0.2

def test_v5_strong_pair_is_periodic(monkeypatch):
    """0094: two strong transits are a periodic signal at their spacing (period aliases P/n not resolved: disclosed in 0094)."""
    monkeypatch.setitem(config.SWITCHES, "flags_v5_0094", True)
    lc = star(P=52.0, t0=10.0, D=6 / 24, depth=4e-3, span=SPAN)
    s = [x for x in run(lc) if x["kind"] == "periodic" and abs(x["period"] - 52) < 0.3]
    assert s and "too-few-transits" not in s[0]["flags"]

@pytest.mark.gpu
def test_duo_rejects_unequal_dips(monkeypatch):
    monkeypatch.setitem(config.SWITCHES, "duotransit", True); lc = star(P=52.0, t0=10.0, D=6 / 24, depth=3e-3, span=SPAN); m = np.abs(lc["t"] - 62) < 3 / 24; lc["f"][m] -= 4e-3
    assert not [s for s in run(lc) if s["kind"] == "duo"]

def rec(period=None, K=40, R="1.5"):
    return {**{t: [] for t in G.TABLES}, "dr4": 9, "ap_xp": [dict(radius_flame=R, teff_gspphot="6000", mass_flame="1.0")], "nss_two_body_orbit": [] if period is None else [dict(period=str(period), semi_amplitude_primary=str(K))]}

def test_dr4_radius():
    assert G.radius(rec())[0] == 1.5 and "DR4 FLAME" in G.radius(rec())[2] and G.radius({**rec(), "ap_xp": []}) is None

def test_dr4_no_answer_is_not_clean(monkeypatch):
    from vic.ops.store import NetworkError
    def down(*a, **k): raise NetworkError("503")
    monkeypatch.setattr(G, "tap", down)
    with pytest.raises(NetworkError): G.target(10.0, 10.0, 10.0)
