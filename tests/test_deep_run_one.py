"""I18: the deep stage's per-lead path ran in no test or gate, so a variable clash crashed every new lead in release 45ba016.
This drives deep.run_one end to end (stage 1 + stage 2) with the network services and verify replaced by stubs."""
import json, sqlite3, pathlib
from vic import deep


def _verify_stub(*a, **k):
    snr = dict(snr=20.0)
    return dict(PDCSAP_FLUX=snr, SAP_FLUX=dict(snr=18.0), inverted_max_snr=5.0, first_half=dict(snr=14.0),
                second_half=dict(snr=14.0), per_transit=dict(n=10, n_positive=9))


def test_run_one_new_lead_and_checkpoint(tmp_path, monkeypatch):
    monkeypatch.setattr(deep, "STATE", tmp_path)
    monkeypatch.setattr(deep, "TRI", tmp_path / "no-triceratops")            # stage 2 without TRICERATOPS
    monkeypatch.setattr(deep, "exofop", lambda tic: ({}, "", [], []))
    monkeypatch.setattr(deep, "prior_reports", lambda j: [])
    monkeypatch.setattr(deep.verify, "run", _verify_stub)
    c = sqlite3.connect(":memory:")
    c.execute("create table targets (tic int, ra real, dec real, sectors text, rad real, teff real, tmag real)")   # tmag: production schema (db.py); 0077 reads it
    c.execute("insert into targets values (1, 10.0, -20.0, '1,2', 1.0, 5700, 10.5)")
    fit = json.dumps(dict(period=3.0, epoch_btjd=1500.0, duration_h=2.0, depth_ppm=1000.0))
    pkg = tmp_path / "pkg"; pkg.mkdir()
    status, res = deep.run_one(c, 7, 1, fit, str(pkg), {})
    assert res["snr"] == 20.0 and "verify" in res["seconds"] and res["reasons"] == []
    assert (tmp_path / "deep_stage1" / "7.json").exists()
    status2, res2 = deep.run_one(c, 7, 1, fit, str(pkg), {})                  # second call reuses the stage-1 checkpoint
    assert res2["seconds"].get("stage1_reused") is True and status2 == status
