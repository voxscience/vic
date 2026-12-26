"""Decision 0111: the 0107 LEO-gate relaxations apply only to signals with >= 4 transits."""
import pytest
from vic import analyze as A


@pytest.fixture
def sw(monkeypatch):
    for k in ("pink_sde_gate", "leo_fa_gate_0085", "leo_gate_0107", "leo_gate_0111"): monkeypatch.setitem(A.SWITCHES, k, True)
    monkeypatch.setitem(A.SWITCHES, "ud_all_snr_0108", True)


def fa(fired):
    return lambda ignore=(), only=None: not [t for t in fired if t not in ignore and (only is None or t in only)]


@pytest.mark.parametrize("pink,ntr,fired,want", [
    (13.3, 2, ["FA:invalid_transits"], False),                # gate escape TIC 9725627: 2 transits keep the 0085 gate
    (15.0, 3, ["FA:invalid_transits", "FA:chi"], False),      # gate escape TIC 188768068
    (13.3, 4, ["FA:invalid_transits"], True),                 # >= 4 transits: 0107 as before
    (15.0, 5, ["FA:chi"], True),                              # 0107: above 14 only unphysical_duration
    (9.0, 2, ["FA:chases"], True),                            # chases still ignored (0085)
    (32.0, 2, ["FA:invalid_transits", "FA:single_event"], True),   # above 20 unchanged (0108 ii)
    (32.0, 2, ["FA:unphysical_duration"], False),
])
def test_rule(sw, pink, ntr, fired, want):
    assert A.strong_enough(0, pink, 0, fill=0.05, fa_ok=fa(fired), ntr=ntr) is want


def test_off_is_0107(sw, monkeypatch):
    monkeypatch.setitem(A.SWITCHES, "leo_gate_0111", False)
    assert A.strong_enough(0, 13.3, 0, fill=0.05, fa_ok=fa(["FA:invalid_transits"]), ntr=2) is True


def test_loss_cause_follows_0111(sw):
    from vic import loss_cause
    h = dict(snr=14, snr_pink=13.3, sde=5, period=56.0, dur_h=3.0, leo_fa=["FA:invalid_transits"], ntr=2)
    assert loss_cause.limit_failures(h, 7.1, 8) == ["LEO-Vetter false-alarm tests: FA:invalid_transits"]
    assert loss_cause.limit_failures(dict(h, ntr=5), 7.1, 8) == []
