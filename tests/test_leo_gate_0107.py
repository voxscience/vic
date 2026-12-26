"""Decision 0107: LEO noise tests gate only at SNR_red <= 14; invalid_transits and dmm never stop; unphysical_duration up to 20."""
import pytest
from vic import analyze as A


@pytest.fixture
def sw(monkeypatch):
    for k in ("pink_sde_gate", "leo_fa_gate_0085", "leo_gate_0107"): monkeypatch.setitem(A.SWITCHES, k, True)
    monkeypatch.setitem(A.SWITCHES, "ud_all_snr_0108", False)          # 0107 alone; 0108 (ii) has its own test
    monkeypatch.setitem(A.SWITCHES, "leo_gate_0111", False)            # 0107 alone; 0111 has its own test (L58/L63)


def fa(fired):
    return lambda ignore=(), only=None: not [w for w in fired if w not in ignore and (only is None or w in only)]


@pytest.mark.parametrize("pink,fired,want", [
    (10.0, ["FA:chi"], False),                    # noise test at low SNR stops
    (15.0, ["FA:chi"], True),                     # above 14 noise tests do not stop
    (15.0, ["FA:unphysical_duration"], False),    # physical test stops up to 20
    (10.0, ["FA:invalid_transits"], True),        # dropped test never stops
    (10.0, ["FA:dmm", "FA:chases"], True),
    (25.0, ["FA:unphysical_duration"], True),     # above 20 no LEO test applies (0085)
    (7.9, [], False),                             # below 8 never
])
def test_rule(sw, pink, fired, want):
    assert A.strong_enough(0, pink, 0, fill=0.05, fa_ok=fa(fired)) is want


def test_off_is_0085(monkeypatch):
    for k in ("pink_sde_gate", "leo_fa_gate_0085"): monkeypatch.setitem(A.SWITCHES, k, True)
    monkeypatch.setitem(A.SWITCHES, "leo_gate_0107", False)
    assert A.strong_enough(0, 15.0, 0, fill=0.05, fa_ok=fa(["FA:chi"])) is False


def test_0108_ud_above_20(sw, monkeypatch):
    monkeypatch.setitem(A.SWITCHES, "ud_all_snr_0108", True)
    assert A.strong_enough(0, 40.0, 0, fill=0.05, fa_ok=fa(["FA:unphysical_duration"])) is False
    assert A.strong_enough(0, 40.0, 0, fill=0.05, fa_ok=fa(["FA:chi"])) is True
    monkeypatch.setitem(A.SWITCHES, "ud_all_snr_0108", False)
    assert A.strong_enough(0, 40.0, 0, fill=0.05, fa_ok=fa(["FA:unphysical_duration"])) is True


def test_0108_residual_window(monkeypatch):
    prev = dict(period=1.888, t0=2457000.0 + 100.0, dur_h=3.23)
    monkeypatch.setitem(A.SWITCHES, "repeat_window_0108", False)
    assert A.repeat_kind(1.888, 100.0 + 0.481 * 1.888, 18.4 / 24, prev)[0] == "residual"      # TOI-1916.01 case, old window
    monkeypatch.setitem(A.SWITCHES, "repeat_window_0108", True)
    assert A.repeat_kind(1.888, 100.0 + 0.481 * 1.888, 18.4 / 24, prev)[0] == "second_dip"
    assert A.repeat_kind(1.888, 100.0 + 0.05 * 1.888, 18.4 / 24, prev)[0] == "residual"       # within 2.5 x 3.23 h
