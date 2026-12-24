"""Decision 0053: S5 grades the secondary-eclipse FAP; secondary_fap's statistic matches vet.py's S2 and its nulls are fair."""
import pathlib, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]

def criteria():
    src = (ROOT / "tools" / "evidence_standard.py").read_text().split("def eb_catalogue")[0]
    g = {}; exec(compile(src.split("CRITERIA = [")[0].split("import")[0] + "import numpy as np\n" + "def num" + src.split("def num", 1)[1], "es", "exec"), g)
    return {k: (gold, silver) for k, _, gold, silver in g["CRITERIA"]}

def test_s5_grades():
    gold, silver = criteria()["S5"]
    assert gold({"sec_fap": 0.3}) and silver({"sec_fap": 0.3})
    assert not gold({"sec_fap": 0.028}) and silver({"sec_fap": 0.028})       # TIC 275509464 on 2026-12-22
    assert not gold({"sec_fap": 0.001}) and not silver({"sec_fap": 0.001})
    assert gold({"sec_fap": None}) is None and gold({}) is None              # not measured: never GOLD

def _lc(seed, P=7.3, t0=0.4, D=0.15, sec=0.0):
    rng = np.random.default_rng(seed); t = np.arange(0, 80, 10 / 1440); r = rng.normal(0, 5e-4, t.size)
    ph = ((t - t0) / P + 0.5) % 1 - 0.5
    r[np.abs(ph * P) < D / 2] -= 1e-3                                         # primary transit
    ph2 = ((t - t0 - 0.5 * P) / P + 0.5) % 1 - 0.5
    r[np.abs(ph2 * P) < D / 2] -= sec                                         # optional secondary eclipse
    return dict(t=t, r=r, sig=np.full(t.size, 5e-4), cx=np.zeros(t.size), cy=np.zeros(t.size)), P, t0, D

def test_noise_passes_and_eclipse_fails(monkeypatch):
    from vic import config as _c   # the tool reproduces the v1 (white-noise) S2 statistic; v5 / 0081 replace it
    monkeypatch.setitem(_c.SWITCHES, "flags_v5_0094", False); monkeypatch.setitem(_c.SWITCHES, "flags_red_noise", False)
    import importlib.util, sys
    spec = importlib.util.spec_from_file_location("secondary_fap", ROOT / "tools" / "secondary_fap.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    from vic.vet import vet
    L, P, t0, D = _lc(1)
    res = m.run_lc(L, P, t0, D, 200, seed=1)
    assert abs(res["s2_recomputed"] - vet(L, P, t0, D, 1.0, 1.0, [])["secondary_sig"]) < 1e-9   # same statistic as S2
    assert res["fap"] > 0.05 and 1.0 < res["null_median"] < 3.5
    L, P, t0, D = _lc(2, sec=4e-4)
    assert m.run_lc(L, P, t0, D, 200, seed=2)["fap"] < 0.01
