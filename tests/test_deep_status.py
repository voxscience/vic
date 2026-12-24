"""deep.final_status: a check that did not run never counts as passed (2026-12-14 outbox audit)."""
import pytest
from vic.deep import final_status

@pytest.fixture(autouse=True)
def fpp_decides(monkeypatch):          # decision 0015 off, also when a trial gate runs the suite with it on
    from vic import config
    monkeypatch.setitem(config.SWITCHES, "fpp_tier_only", False)

def test_fpp_failure_is_incomplete():
    info = dict(prior_reports=[], FPP="failed: FileNotFoundError(2, 'No such file')")
    assert final_status([], info) == "INCOMPLETE" and "incomplete" in info

def test_missing_fpp_is_incomplete():
    assert final_status([], dict(prior_reports=[])) == "INCOMPLETE"
    assert final_status([], dict(prior_reports=[], FPP=0.01)) == "INCOMPLETE"      # NFPP missing
    assert final_status([], dict(prior_reports=[], FPP=float("nan"), NFPP=0.0)) == "INCOMPLETE"

def test_numeric_fpp_is_strong():
    assert final_status([], dict(prior_reports=[], FPP=0.01, NFPP=1e-5)) == "STRONG"

def test_reasons_and_prior_take_precedence():
    assert final_status(["difference image offset"], dict(prior_reports=[], FPP=0.01, NFPP=1e-5)) == "DEMOTED"
    assert final_status([], dict(prior_reports=[{"who": "x"}], FPP="failed")) == "CHECK_PRIOR"


def test_offtarget_difference_image_is_held_not_strong():
    assert final_status([], dict(needs_review="difference image: source 30\" from target", FPP=0.001, NFPP=1e-5)) == "CHECK_PIXELS"
    assert final_status([], dict(FPP=0.001, NFPP=1e-5)) == "STRONG"
