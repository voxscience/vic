"""Decision 0055: S6 needs Gaia DR3 RUWE <= 1.4 for GOLD; any measured RUWE is SILVER; missing is not measured."""
from test_secondary_fap import criteria

def test_s6_grades():
    gold, silver = criteria()["S6"]
    assert gold({"ruwe": 0.82}) and silver({"ruwe": 0.82})
    assert gold({"ruwe": 1.4})
    assert not gold({"ruwe": 4.12}) and silver({"ruwe": 4.12})               # TIC 470268692 on 2026-12-22
    assert gold({"ruwe": None}) is None and silver({}) is None               # not measured: never GOLD
