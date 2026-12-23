"""Gaia DR4 'Unknown table' during an outage is retried and ends as NetworkError (postpone), not ValueError (ERROR)."""
import pytest, requests
from vic import gaia_dr4
from vic.ops.store import NetworkError

class R:
    def __init__(self, code, text): self.status_code, self.text = code, text

def test_unknown_table_is_transient(monkeypatch):
    calls = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: calls.append(1) or R(400, "Unknown table 'gaiadr4.gaia_source'"))
    monkeypatch.setattr(gaia_dr4.time, "sleep", lambda s: None)
    with pytest.raises(NetworkError): gaia_dr4.tap("SELECT 1", tries=3)
    assert len(calls) == 3

def test_real_bad_query_still_raises(monkeypatch):
    monkeypatch.setattr(requests, "post", lambda *a, **k: R(400, "Syntax error near SELEC"))
    with pytest.raises(ValueError): gaia_dr4.tap("SELEC 1", tries=3)

def test_recovers_after_outage(monkeypatch):
    seq = [R(400, "Unknown table x"), R(503, ""), R(200, "a,b\n1,2\n")]
    monkeypatch.setattr(requests, "post", lambda *a, **k: seq.pop(0))
    monkeypatch.setattr(gaia_dr4.time, "sleep", lambda s: None)
    assert gaia_dr4.tap("SELECT 1", tries=5) == [{"a": "1", "b": "2"}]

def test_target_cache_returns_identical_answer_without_network(monkeypatch, tmp_path):
    monkeypatch.setenv("VIC_FILE_CACHE", str(tmp_path)); monkeypatch.setattr(gaia_dr4, "_CACHE", None)
    calls = []
    def fake(ra, dec, tmag): calls.append(1); return {"dr4": 42, "ap_xp": [{"radius_flame": "1.1"}]}
    monkeypatch.setattr(gaia_dr4, "_target", fake)
    a = gaia_dr4.target(10.0, -5.0, 11.2); b = gaia_dr4.target(10.0, -5.0, 11.2)
    assert a == b == {"dr4": 42, "ap_xp": [{"radius_flame": "1.1"}]} and len(calls) == 1
    monkeypatch.setattr(gaia_dr4, "_target", lambda *a: calls.append(1) or None)
    assert gaia_dr4.target(1.0, 2.0, None) is None and gaia_dr4.target(1.0, 2.0, None) is None and len(calls) == 2

def test_target_failure_is_not_cached(monkeypatch, tmp_path):
    monkeypatch.setenv("VIC_FILE_CACHE", str(tmp_path)); monkeypatch.setattr(gaia_dr4, "_CACHE", None)
    def down(*a): raise NetworkError("Gaia DR4 query failed (HTTP 503)")
    monkeypatch.setattr(gaia_dr4, "_target", down)
    with pytest.raises(NetworkError): gaia_dr4.target(3.0, 4.0, 9.0)
    monkeypatch.setattr(gaia_dr4, "_target", lambda *a: {"dr4": 7})
    assert gaia_dr4.target(3.0, 4.0, 9.0) == {"dr4": 7}
