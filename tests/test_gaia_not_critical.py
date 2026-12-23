"""Decision 0050: Gaia is not on the critical path. A lookup that does not answer leaves the review complete and marked pending;
recheck_pending() completes it when Gaia answers, keeping deep results if nothing changes and clearing them if anything does."""
import json, pytest, requests
from vic import review as R, gaia_dr4
from vic.db import connect
from vic.ops.store import NetworkError

def test_dr3_radius_failure_raises_instead_of_none(monkeypatch):
    def down(*a, **k): raise requests.ConnectionError("503")
    monkeypatch.setattr(requests, "get", down); monkeypatch.setattr(requests, "post", down); monkeypatch.setattr(R.time, "sleep", lambda s: None)
    with pytest.raises(NetworkError): R.gaia_star_params(10.0, 20.0, 11.0)

def db(tmp_path):
    c = connect(str(tmp_path / "t.db")); c.execute(R.SCHEMA)
    c.execute("INSERT INTO signals(id,tic,period,t0,dur_h,depth_ppm,snr,kind,verdict) VALUES(1,7,5.0,2459000.0,3.0,500,12,'periodic','CANDIDATE')")
    fit = dict(rstar=1.0, gaia_blends=[], gaia_pending=["Gaia DR4"])
    c.execute("INSERT INTO reviews(signal_id,tic,status,score,reasons,fit,package,utc,deep) VALUES(1,7,'STRONG',12,'',?,'/p','t','{\"FPP\": 0.001}')", (json.dumps(fit),))
    return c

def test_gaia_still_down_changes_nothing(tmp_path, monkeypatch):
    c = db(tmp_path)
    def down(*a, **k): raise NetworkError("503")
    monkeypatch.setattr(gaia_dr4, "tap", down)
    monkeypatch.setattr(R, "review_signal", lambda *a: pytest.fail("must not review while Gaia is down"))
    assert R.recheck_pending(c, None, {}) == (0, 0)

def test_unchanged_keeps_deep_and_clears_pending(tmp_path, monkeypatch):
    c = db(tmp_path); monkeypatch.setattr(gaia_dr4, "tap", lambda *a, **k: [])
    monkeypatch.setattr(R, "review_signal", lambda *a: ("SHORTLIST", 12, [], dict(rstar=1.0, gaia_blends=[], gaia_pending=[]), None))
    assert R.recheck_pending(c, None, {}) == (1, 0)
    st, deep, fit = c.execute("SELECT status, deep, fit FROM reviews").fetchone()
    assert st == "STRONG" and deep and json.loads(fit)["gaia_pending"] == []

def test_changed_replaces_review_and_clears_deep(tmp_path, monkeypatch):
    c = db(tmp_path); monkeypatch.setattr(gaia_dr4, "tap", lambda *a, **k: [])
    monkeypatch.setattr(R, "review_signal", lambda *a: ("REJECTED", 12, ["Gaia DR4: star at P, an eclipsing binary (velocity orbit)"],
                                                        dict(rstar=1.0, gaia_blends=[], gaia_pending=[]), None))
    assert R.recheck_pending(c, None, {}) == (1, 1)
    st, deep, reasons = c.execute("SELECT status, deep, reasons FROM reviews").fetchone()
    assert st == "REJECTED" and deep is None and "eclipsing binary" in reasons

def test_new_radius_counts_as_change(tmp_path, monkeypatch):
    c = db(tmp_path); monkeypatch.setattr(gaia_dr4, "tap", lambda *a, **k: [])
    monkeypatch.setattr(R, "package", lambda *a: "/new")
    monkeypatch.setattr(R, "review_signal", lambda *a: ("SHORTLIST", 12, [], dict(rstar=1.31, gaia_blends=[], gaia_pending=[]), None))
    assert R.recheck_pending(c, None, {}) == (1, 1)
    assert c.execute("SELECT status, deep, package FROM reviews").fetchone() == ("SHORTLIST", None, "/new")

def test_dropping_out_again_stays_pending(tmp_path, monkeypatch):
    c = db(tmp_path); monkeypatch.setattr(gaia_dr4, "tap", lambda *a, **k: [])
    monkeypatch.setattr(R, "review_signal", lambda *a: ("SHORTLIST", 12, [], dict(rstar=1.0, gaia_blends=[], gaia_pending=["Gaia DR4"]), None))
    assert R.recheck_pending(c, None, {}) == (0, 0)
    assert json.loads(c.execute("SELECT fit FROM reviews").fetchone()[0])["gaia_pending"] == ["Gaia DR4"]
