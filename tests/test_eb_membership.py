"""K2 membership in the Villanova live TESS EB catalogue (fixed 2026-12-23): a page alone is not membership."""
import importlib.util, pathlib, types, sys, re

def _fn():
    src = (pathlib.Path(__file__).resolve().parents[1] / "tools" / "evidence_standard.py").read_text()
    i = src.index("def villanova_member"); j = src.index("\ndef eb_catalogue")
    import html, requests
    ns = dict(re=re, html=html, requests=requests); exec(src[i:j], ns); return ns["villanova_member"]

class R:
    def __init__(self, text, code=200): self.text, self.status_code = text, code

HEAD = "<h1>TIC {t} details</h1>"
def page(t, body): return lambda url, timeout=30: R(HEAD.format(t=t) + body)

def test_rejected_signal_is_not_member():
    assert _fn()(220479565, page(220479565, "<th>Last modification date</th><td>1</td><td>False</td><td>None</td>")) is False

def test_catalogued_signal_is_member():
    assert _fn()(38023570, page(38023570, "<th>Last modification date</th><td>1</td><td>True</td><td>1468.8</td>")) is True

def test_staged_is_member_and_no_table_is_not():
    assert _fn()(1, page(1, "This system is currently staged for inclusion in the TESS EB catalog.")) is True
    assert _fn()(2, page(2, "<th>Sectors</th><td>3, 4</td>")) is False

def test_unreadable_page_is_unknown():
    assert _fn()(3, lambda url, timeout=30: R("error", 503)) is None
    assert _fn()(4, lambda url, timeout=30: R("<html>maintenance</html>")) is None
