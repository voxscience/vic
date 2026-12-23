"""Decision 0056: Gaia circuit breaker fails fast after repeated failures; fixed-release answers are cached, failures never."""
import time, pytest, requests
from vic import gaia_dr4 as G
from vic.ops.store import NetworkError

class Resp:
    def __init__(self, code, text): self.status_code, self.text = code, text

@pytest.fixture(autouse=True)
def fresh(monkeypatch, tmp_path):
    monkeypatch.setenv("VIC_FILE_CACHE", str(tmp_path)); monkeypatch.setattr(G, "_CACHE", None)
    monkeypatch.setattr(G, "_BRK", dict(fails=0, until=0.0)); monkeypatch.setattr(G.time, "sleep", lambda s: None)

def test_breaker_fails_fast(monkeypatch):
    calls = []
    def down(*a, **k): calls.append(1); raise requests.ConnectionError("down")
    monkeypatch.setattr(requests, "post", down)
    with pytest.raises(NetworkError): G.query_csv("SELECT 1", tries=2, timeout=1)
    with pytest.raises(NetworkError): G.query_csv("SELECT 2", tries=2, timeout=1)   # third failure opens the breaker
    n = len(calls)
    with pytest.raises(NetworkError): G.query_csv("SELECT 3", tries=2, timeout=1)
    with pytest.raises(NetworkError): G.tap("SELECT 4", tries=2, timeout=1)
    assert len(calls) == n == 3                                                      # no request while open
    G._BRK["until"] = time.time() - 1                                                # after the pause one request probes again
    monkeypatch.setattr(requests, "post", lambda *a, **k: Resp(200, "a\n1\n"))
    assert G.query_csv("SELECT 5") == "a\n1\n"

def test_answers_cached_failures_not(monkeypatch):
    n = []
    monkeypatch.setattr(requests, "post", lambda *a, **k: (n.append(1), Resp(500, "busy"))[1])
    with pytest.raises(NetworkError): G.query_csv("SELECT x", tries=1)
    monkeypatch.setattr(requests, "post", lambda *a, **k: (n.append(1), Resp(200, "a\n2\n"))[1])
    assert G.query_csv("SELECT x") == "a\n2\n" and G.query_csv("SELECT x") == "a\n2\n"
    assert len(n) == 2                                                               # failure retried, answer served from cache
