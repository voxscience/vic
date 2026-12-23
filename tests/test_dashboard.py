"""Vic dashboard: distinct planets counted as the scoreboard counts them, and day-over-day change from distinct counts only."""
import time
from vic.ops import dashboard as d


def test_planets_merge_repackaged_signal_and_grade_by_newest():
    # decision 0046: a re-detection is one planet, graded by its newest package even when an older one was better
    cards = [dict(tic=1, period=10.0, tier="GOLD", signal_id=1), dict(tic=1, period=10.0004, tier="BRONZE", signal_id=2),
             dict(tic=1, period=20.0, tier="SILVER", signal_id=3), dict(tic=2, period=10.0, tier="SILVER", signal_id=4),
             dict(tic=3, period=5.0, tier="SILVER", signal_id=5), dict(tic=3, period=5.0001, tier="GOLD", signal_id=6)]
    g = d.planets(cards)
    assert [(x["tic"], x["tier"]) for x in g] == [(1, "BRONZE"), (1, "SILVER"), (2, "SILVER"), (3, "GOLD")]


def test_deltas_use_distinct_columns_at_least_a_day_old():
    old = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 90000))
    new = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 3600))
    rows = [dict(utc=old, gold="11", silver="85", bronze="64", gold_d="6", silver_d="57", bronze_d="65"),
            dict(utc=new, gold="11", gold_d="9", silver_d="64", bronze_d="55")]
    assert d.deltas(dict(GOLD=9, SILVER=64, BRONZE=55), rows) == dict(GOLD=3, SILVER=7, BRONZE=-10)
    assert d.deltas(dict(GOLD=9, SILVER=64, BRONZE=55), rows[1:]) == {}


def test_provisional_rule():
    import sqlite3
    c = sqlite3.connect(":memory:"); c.execute("CREATE TABLE reviews(signal_id INTEGER, deep TEXT)")
    c.execute("INSERT INTO reviews VALUES(1, '{\"contrast_curve\": null}'), (2, '{\"contrast_curve\": \"cc.csv\"}')")
    ok = dict(tier="SILVER", short_of_gold=["A1"], evidence=dict(nfpp=0.0005, fpp=0.03), signal_id=1)
    assert d.provisional(c, ok)
    assert not d.provisional(c, dict(ok, signal_id=2))                                   # imaging already used
    assert not d.provisional(c, dict(ok, evidence=dict(nfpp=0.002, fpp=0.03)))             # NFPP not at GOLD level
    assert not d.provisional(c, dict(ok, short_of_gold=["A1", "D2"]))                     # another shortfall
    assert not d.provisional(c, dict(ok, tier="GOLD", short_of_gold=[]))


def test_newer_copy_waiting_for_a_measurement_does_not_decide():
    full = dict(D1="gold", A2="gold", K1="gold")
    old = dict(tic=1, period=10.0, tier="GOLD", signal_id=1, results=full, evidence=dict(diff_sigma=None))
    new_k1 = dict(tic=1, period=10.0, tier="BRONZE", signal_id=2, results=dict(full, K1="not measured"), evidence=dict(diff_sigma=None))
    new_a2 = dict(tic=1, period=10.0, tier="SILVER", signal_id=3, results=dict(full, A2="silver"), evidence=dict(diff_sigma=None))
    g = d.planets([old, new_k1, new_a2], ffi_tried=frozenset({1}))[0]
    assert g["tier"] == "GOLD" and g["cards"][0]["signal_id"] == 1 and g["waiting"]
    g = d.planets([old, new_k1, new_a2], ffi_tried=frozenset({1, 3}))[0]       # A2 measured on the newest copy: it decides
    assert g["tier"] == "SILVER" and not g["waiting"]
    fail = dict(tic=1, period=10.0, tier="BRONZE", signal_id=4, results=dict(full, D1="FAIL"), evidence=dict(diff_sigma=0.5))
    assert d.planets([old, fail], ffi_tried=frozenset({1}))[0]["tier"] == "BRONZE"   # a measured failure on the newest copy counts


def test_trust_goals_and_freeze_banner(tmp_path, monkeypatch):
    # decision 0061: no GOLD-count goal; trust-standard goals; a FREEZE file is shown on the page
    import sqlite3, json
    monkeypatch.setattr(d, "STATE", tmp_path); monkeypatch.setattr(d, "SCOREBOARD", tmp_path)
    for f, v in (("ffi_tried", lambda c: set()), ("mark_provisional", lambda c, g: g), ("history", lambda: []), ("releases", lambda: []),
                 ("gold_gallery", lambda c, g: []), ("activity", lambda n=30: []), ("health", lambda s, l: []),
                 ("speed", lambda c: []), ("totals", lambda c: [])):
        monkeypatch.setattr(d, f, v)
    (tmp_path / "trust_status.json").write_text(json.dumps(dict(passed=1, total=17, calib_fp_top=None, unexplained_losses=61)))
    (tmp_path / "FREEZE").write_text("Frozen for testing.")
    out = d.data(sqlite3.connect(":memory:"), dict(utc="2026-12-23T00:00:00Z", release="x"))
    keys = [g["key"] for g in out["goals"]]
    assert "gold" not in keys and keys[:3] == ["trust", "fp_top", "lost"]
    assert out["frozen"] == "Frozen for testing." and out["trust"]["total"] == 17
    assert "id=freeze" in d.PAGE and "trustbig" in d.PAGE and "GOLD planets found" not in d.PAGE
