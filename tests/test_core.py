"""Unit tests: run with  .venv\\Scripts\\python.exe -m pytest -q tests  (part of tools/gate.py)."""
import sqlite3, numpy as np, pytest
from vic import truth
from vic.known import alias
from vic.config import settings_hash, SETTINGS
from vic import db as dbmod

def fake_lc(sectors=(10, 11), cadence_min=2.0, noise=300e-6, seed=1):
    rng = np.random.default_rng(seed)
    ts, ss = [], []
    for i, s in enumerate(sectors):
        t = np.arange(0, 27, cadence_min / 1440) + 1500 + 30 * i
        ts.append(t); ss.append(np.full(len(t), s, np.int16))
    t = np.concatenate(ts); sec = np.concatenate(ss)
    f = 1 + rng.normal(0, noise, len(t))
    return dict(t=t, f=f, e=np.full(len(t), noise), cx=np.zeros(len(t)), cy=np.zeros(len(t)), sector=sec, meta={})

def test_settings_hash_is_stable():
    assert settings_hash() == settings_hash() and len(settings_hash()) == 16
    assert SETTINGS["candidate"]["min_transits"] == 3

def test_selection_is_deterministic_and_near_fraction():
    picks = [truth.selected(t, "inject", 0.03) for t in range(20000)]
    assert picks == [truth.selected(t, "inject", 0.03) for t in range(20000)]
    assert 0.02 < np.mean(picks) < 0.04

def test_injected_depth_matches_radius_ratio():
    lc = fake_lc(noise=1e-9)
    out, p = truth.inject(lc, rad=1.0, teff=5800, tic=123)
    k2 = p["rp_rs"] ** 2
    assert 0.7 * k2 < p["depth_ppm"] / 1e6 < 1.6 * k2      # limb darkening deepens central transits
    assert np.all(out["f"] <= lc["f"] + 1e-12)              # injection only removes light
    assert p["n_in_data"] >= 1

def test_invert_and_scramble_preserve_points():
    lc = fake_lc()
    inv = truth.invert(lc)
    assert np.allclose(inv["f"] - 1, -(lc["f"] - 1))
    sc = truth.scramble(lc, tic=5)
    assert sc is not None and len(sc["t"]) == len(lc["t"])
    assert np.all(np.diff(sc["t"]) >= 0)
    for s in np.unique(lc["sector"]):   # each sector keeps its own internal spacing
        assert np.allclose(np.diff(sc["t"][sc["sector"] == s]), np.diff(lc["t"][lc["sector"] == s]))

def test_match_recovers_period_and_aliases():
    p = dict(period=10.0, t0=2460000.0, dur_h=3.0)
    assert truth.match(p, [dict(kind="periodic", period=10.02, t0=2460000.01, snr=12, verdict="CANDIDATE")])["recovered"] == 1
    assert truth.match(p, [dict(kind="periodic", period=5.0, t0=2460000.0, snr=12)])["recovered_as"] == "half"
    assert truth.match(p, [dict(kind="periodic", period=13.0, t0=2460000.0, snr=12)])["recovered"] == 0

def test_alias_detection():
    assert alias(20.0, 10.0, tol=0.003) is not None
    assert alias(17.39276, 6.2645, tol=0.003) is None    # candidate B is not an alias of TOI-7333 b

def test_migrations_apply_once_and_are_recorded(tmp_path):
    c = sqlite3.connect(tmp_path / "t.db", isolation_level=None)
    dbmod.migrate(c); dbmod.migrate(c)
    rows = c.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall()
    assert [r[0] for r in rows] == list(range(1, len(dbmod.MIGRATIONS) + 1))
    assert "run_id" in [r[1] for r in c.execute("PRAGMA table_info(signals)")]
