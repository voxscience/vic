import os, sys, pathlib, tempfile
# Never the live data folder (2026-12-21: a test run without VIC_ROOT emptied the live database). Set before any vic import.
if os.environ.get("VIC_ROOT", "").rstrip("/") in ("", "/var/lib/vic", r"C:\Vic"):
    os.environ["VIC_ROOT"] = tempfile.mkdtemp(prefix="vic-test-")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.pop("VIC_FILE_CACHE", None)      # a fake reply of a test must never reach the cache that trial gates read

import pytest

@pytest.fixture(autouse=True)
def _no_gaia_dr4_cache(monkeypatch):
    """Decision 0049: tests never read or write the Gaia DR4 answer cache (a fake answer must not be kept or reused); the cache
    tests switch it on themselves with their own temporary file."""
    from vic import gaia_dr4
    monkeypatch.setattr(gaia_dr4, "_CACHE", False)


@pytest.fixture(autouse=True)
def _gaia_breaker_closed(monkeypatch):
    """Decision 0056: the Gaia circuit breaker is module state; each test starts with it closed."""
    from vic import gaia_dr4
    monkeypatch.setattr(gaia_dr4, "_BRK", dict(fails=0, until=0.0))


def _has_gpu():
    try:
        import cupy
        return cupy.cuda.runtime.getDeviceCount() > 0
    except Exception:
        return False

def pytest_configure(config):
    config.addinivalue_line("markers", "gpu: needs a CUDA GPU; skipped, with the reason shown, where none is present (CI). The gate always runs them.")

def pytest_collection_modifyitems(config, items):
    import pytest
    if _has_gpu(): return
    for it in items:
        if "gpu" in it.keywords: it.add_marker(pytest.mark.skip(reason="no CUDA GPU on this machine"))
