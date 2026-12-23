"""Phase 3 search switches (decisions 0018-0024). The light curves are synthetic."""
import numpy as np, pytest
from vic import analyze as A, bls_gpu, config, fetch, prep, vet
NAMES = ("wide_duration", "sturges_detrend", "pmax_stretch", "alias_check", "masked_redetrend", "quality_17087", "native_vet", "cadence_count")

@pytest.fixture(autouse=True)
def off(monkeypatch):
    for n in NAMES + ("transit_safe_filter", "pink_snr_gate", "pink_sde_gate"): monkeypatch.setitem(config.SWITCHES, n, False)

def star(P=4.3, t0=2.0, D=3 / 24, depth=2e-3, span=((0, 27), (27.9, 54)), cad=2 / 1440, noise=1e-3, wave=0.0, seed=1):
    g = np.random.default_rng(seed); t = np.concatenate([np.arange(a, b, cad) for a, b in span]); s = np.concatenate([np.full(len(np.arange(a, b, cad)), i + 1) for i, (a, b) in enumerate(span)]).astype(np.int16)
    f = 1 + g.normal(0, noise, len(t)) + wave * np.sin(2 * np.pi * t / 5); ph = ((t - t0) / P + 0.5) % 1 - 0.5; f = f - depth * (np.abs(ph * P) < D / 2)
    z = np.zeros(len(t)); return dict(t=t, f=f, e=np.full(len(t), noise), cx=z, cy=z.copy(), sector=s, meta={})

ROW = dict(rad=1.0, teff=5700)
def best(lc): d = A.prepare(lc, ROW); r, s, _ = A.analyze(1, d, {}, ROW, []); return r, s, d

@pytest.mark.gpu
@pytest.mark.parametrize("name", ("",) + NAMES)
def test_planet_found_with_each_switch(monkeypatch, name):
    if name: monkeypatch.setitem(config.SWITCHES, name, True)
    _, s, _ = best(star()); assert s and abs(s[0]["period"] / 4.3 - 1) < 0.002 and s[0]["verdict"] == "CANDIDATE"

def test_longest_stretch():
    t = np.r_[np.arange(0, 27, 0.1), np.arange(28, 54, 0.1), np.arange(400, 427, 0.1)]; assert 53 < A.longest_stretch(t) < 54.1

@pytest.mark.gpu
def test_long_track(monkeypatch):
    monkeypatch.setitem(config.SWITCHES, "pmax_stretch", True)
    r, s, _ = best(star(P=22.0, t0=5.0, D=6 / 24, depth=4e-3, span=((0, 27), (60, 87), (120, 147), (180, 207))))
    assert r["pmax_d"] < 14 and [x["verdict"] for x in s if abs(x["period"] / 22 - 1) < 0.002] == ["LONG"] and not any(x["verdict"] == "CANDIDATE" for x in s if x["period"] > r["pmax_d"])

def test_alias_is_corrected():
    d = A.prepare(star(P=3.0, depth=3e-3), ROW); w = 1 / d["sig"] ** 2; y = d["r"] - np.average(d["r"], weights=w)
    for wrong in (6.0, 1.5): assert abs(vet.aliases(d["t"], y, w, wrong, 2.0, 3 / 24, 1.0, 0.5, 30, 1.05)[0] / 3 - 1) < 0.002
    assert abs(vet.aliases(d["t"], y, w, 3.0, 2.0, 3 / 24, 1.0, 0.5, 30, 1.05)[0] / 3 - 1) < 0.002

def test_redetrend_restores_depth():
    d = A.prepare(star(P=6.0, D=9 / 24, depth=3e-3, noise=3e-4), ROW); w = 1 / d["sig"] ** 2
    a = vet.box_fit(d["t"], d["r"], w, 6.0, 2.0, 9 / 24)["depth"]; n = prep.redetrend(d, 6.0, 2.0, 9 / 24); b = vet.box_fit(n["t"], n["r"], w, 6.0, 2.0, 9 / 24)["depth"]
    assert abs(b - 3e-3) < 1e-4 and abs(b - 3e-3) <= abs(a - 3e-3) + 1e-5

def test_native_points(monkeypatch):
    monkeypatch.setitem(config.SWITCHES, "native_vet", True); d = A.prepare(star(), ROW); n = d["native"]
    assert len(n["t"]) > 4 * len(d["t"]) and abs(np.median(n["r"])) < 2e-4; m = vet.mask(d, 4.3, 2.0, 3 / 24); assert len(m["native"]["t"]) < len(n["t"]) and len(m["native"]["r"]) == len(m["native"]["t"])

def test_quality(monkeypatch):
    q = np.array([0, 1, 64, 4096, 16384]); assert list(fetch.good_quality(q)) == [True, False, False, False, False]
    monkeypatch.setitem(config.SWITCHES, "quality_17087", True); assert list(fetch.good_quality(q)) == [True, False, True, True, False]

def test_wide_durations(monkeypatch):
    a = bls_gpu.duration_range(np.array([10.0]), 1.0); monkeypatch.setitem(config.SWITCHES, "wide_duration", True); b = bls_gpu.duration_range(np.array([10.0]), 1.0); assert b[0] > a[0] and b[1] > a[1]

def test_sturges_removes_trend():
    g = np.random.default_rng(0); s = np.linspace(9, 4, 20000) + g.normal(0, 0.3, 20000); s[15000] += 5; z = bls_gpu.sturges(s); assert z.argmax() == 15000 and z[15000] > 8

def test_file_cache(monkeypatch, tmp_path):
    n = []
    class R: status_code = 200; content = b"SIMPLE data"
    monkeypatch.setenv("VIC_FILE_CACHE", str(tmp_path)); monkeypatch.setattr(fetch._session, "get", lambda *a, **k: (n.append(1), R())[1])
    assert fetch._get("http://x/a") == fetch._get("http://x/a") == b"SIMPLE data" and len(n) == 1

@pytest.mark.gpu
def test_30_minute_data(monkeypatch):
    lc = star(P=3.1, D=2.4 / 24, depth=6e-3, cad=30 / 1440, noise=5e-4, span=((0, 27), (27.9, 54)))
    s = best(lc)[1]; assert s[0]["ntr"] == 0 and s[0]["verdict"] == "WEAK"          # the defect
    monkeypatch.setitem(config.SWITCHES, "cadence_count", True); s = best(lc)[1]; assert s[0]["ntr"] >= 15 and s[0]["verdict"] == "CANDIDATE"

def test_redetrend_removes_shoulders():
    """The 1 d median leaves bright shoulders beside a long shallow transit; upside down they are dips and raise the noise floor (D2)."""
    d = A.prepare(star(P=3.0, D=8 / 24, depth=1e-3, noise=3e-3), ROW); n = prep.redetrend(d, 3.0, 2.0, 8 / 24); ph = np.abs((((d["t"] - 2.0) / 3.0 + 0.5) % 1 - 0.5) * 3.0) * 24
    side, far = (ph > 4.5) & (ph < 9), ph > 20; lift = lambda x: x["r"][side].mean() - x["r"][far].mean()
    assert lift(d) > 1.5e-4 and lift(n) < 0.4 * lift(d)
