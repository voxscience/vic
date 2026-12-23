"""Difference images (decision 0016), samples and the headline (0014), on synthetic data."""
import numpy as np, pytest
from vic import ffi_diff as F, numbers as N

@pytest.fixture
def prf(monkeypatch):
    g = (np.arange(117) - 58) / 9.0; z = np.exp(-(g[:, None] ** 2 + g[None, :] ** 2) / 2 / 0.75 ** 2)
    monkeypatch.setattr(F, "prf_cube", lambda *a: np.broadcast_to(z, (5, 5, 117, 117))); return F.Prf(10, 1, 1, 1000.3, 900.7)

def cut(prf, src, depth, at, n=3000, seed=0, halo=0.0):
    """src: [(x, y, flux)]; at: index of the source that dims."""
    t = np.arange(n) * 10 / 1440; rng = np.random.default_rng(seed); imgs = [f * prf(x, y) for x, y, f in src]
    F_ = sum(imgs)[None] + rng.normal(0, 3, (n, F.N, F.N)) + 100 + 5 * t[:, None, None]; inn = np.abs((t - 2 + 1.5) % 3 - 1.5) < 0.06
    F_[inn] -= depth * imgs[at] + halo; return dict(t=t, F=F_, q=np.zeros(n, int), x=src[0][0], y=src[0][1])

def result(c, prf, expect=None): im = F.diff(c, 3.0, 2.0, 0.12); return F.verdict([F.measure(c["x"], c["y"], im, prf, expect)])

def test_signal_on_target_and_on_neighbour(prf):
    src = [(10.2, 10.4, 5000.0), (12.1, 8.9, 8000.0)]
    a = result(cut(prf, src, 0.01, 0), prf); assert a["verdict"] == "ON_TARGET" and a["best"]["offset_arcsec"] < 4 and abs(a["best"]["aperture_sig"]) < 3.5
    b = result(cut(prf, src, 0.02, 1), prf); assert b["verdict"] == "OFF_TARGET" and abs(b["best"]["offset_arcsec"] - 21 * np.hypot(1.9, 1.5)) < 4 and b["best"]["aperture_sig"] > 3

def test_a_varying_neighbour_is_not_an_off_target_signal(prf):
    src = [(10.2, 10.4, 5000.0), (13.2, 8.4, 20000.0)]; c = cut(prf, src, 0.01, 0); inn = np.abs((c["t"] - 2 + 1.5) % 3 - 1.5) < 0.06
    c["F"][inn] -= 0.01 * 20000 * prf(13.2, 8.4); assert result(c, prf)["verdict"] == "OFF_TARGET" and result(c, prf, 50.0)["verdict"] == "INCONCLUSIVE"
    assert result(cut(prf, src, 0.01, 1), prf, 50.0)["verdict"] == "OFF_TARGET"          # only the neighbour dims

def test_variable_star_far_away_does_not_hide_the_signal(prf):
    a = result(cut(prf, [(10.2, 10.4, 5000.0), (18.0, 3.0, 60000.0)], 0.0, 0), prf)["best"]; c = cut(prf, [(10.2, 10.4, 5000.0), (18.0, 3.0, 60000.0)], 0.01, 0)
    inn = np.abs((c["t"] - 2 + 1.5) % 3 - 1.5) < 0.06; c["F"][inn] -= 0.01 * 60000 * prf(18.0, 3.0); b = result(c, prf)
    assert b["verdict"] == "ON_TARGET" and b["best"]["far_sig"] > 20 and a["far_sig"] < 6

def test_nothing_there_is_inconclusive(prf):
    assert result(cut(prf, [(10.2, 10.4, 5000.0)], 0.0, 0), prf)["verdict"] == "INCONCLUSIVE" and F.verdict([])["verdict"] == "NO_DATA"

def test_bad_cadences_and_other_planets_are_left_out(prf):
    c = cut(prf, [(10.2, 10.4, 5000.0)], 0.01, 0); n = F.diff(c, 3.0, 2.0, 0.12)["n"]
    c["q"][np.abs(c["t"] - 2) < 0.06] = 8; assert F.diff(c, 3.0, 2.0, 0.12)["n"] == n - 1
    assert F.diff(c, 3.0, 2.0, 0.12, others=[(100.0, 5.0, 0.2)])["n"] == n - 2

def test_best_quality_sector_decides():
    r = lambda q, o: dict(fit_snr=9, quality=q, offset_arcsec=o, core_sig=9, halo_ratio=4)
    assert F.verdict([r(0.9, 3), r(0.4, 60)])["verdict"] == "ON_TARGET" and F.verdict([r(0.25, 3)])["verdict"] == "INCONCLUSIVE"

def test_poisson_limits():
    lo, hi = N.poisson(0); assert lo == 0 and 1.1 < hi < 1.2
    lo, hi = N.poisson(4); assert 2.0 < lo < 2.2 and 7.1 < hi < 7.2

def test_spoc_report():
    ns = 'xmlns:dv="http://x"'; off = lambda n, v: f'<dv:{n}><dv:meanSkyOffset value="{v}" uncertainty="2.5"/></dv:{n}>'
    xml = (f'<dv:r {ns}><dv:planetResults><dv:modelParameter name="orbitalPeriodDays" value="3.0"/>' + off("msTicCentroidOffsets", 1.2) + off("msControlCentroidOffsets", 9.3) +
           '</dv:planetResults><dv:planetResults><dv:modelParameter name="orbitalPeriodDays" value="7.7"/>' + off("msTicCentroidOffsets", 40) + '</dv:planetResults></dv:r>').encode()
    r = F.parse_dv(xml, 3.001, "f"); assert [(x["reference"], x["offset_arcsec"], x["significant"]) for x in r] == [("TIC", 1.2, False), ("out of transit", 9.3, True)]
    assert F.parse_dv(xml, 5.0) == [] and F.parse_dv(xml, 7.7)[0]["significant"]
