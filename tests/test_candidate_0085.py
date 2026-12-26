"""Decision 0085: CANDIDATE at red-noise SNR > 8 with the LEO-Vetter FA suite except chases, or SNR > 20."""
from vic import analyze, loss_cause
from vic.config import SWITCHES


def test_0085_rule(monkeypatch):
    monkeypatch.setitem(SWITCHES, "pink_sde_gate", True); monkeypatch.setitem(SWITCHES, "leo_fa_gate", True)
    monkeypatch.setitem(SWITCHES, "leo_fa_gate_0085", True); monkeypatch.setitem(SWITCHES, "leo_gate_0107", False)   # the 0085 rule itself
    only_chases = lambda ignore=(): not [w for w in ["FA:chases"] if w not in ignore]
    weak = lambda ignore=(): False
    assert analyze.strong_enough(9, 9.0, 3, 0.01, fa_ok=only_chases)            # SNR 9, only chases fired -> CANDIDATE
    assert not analyze.strong_enough(9, 9.0, 3, 0.01, fa_ok=weak)               # another FA test fired
    assert not analyze.strong_enough(7, 7.9, 3, 0.01, fa_ok=only_chases)        # below SNR 8
    assert analyze.strong_enough(25, 21.0, 3, 0.01, fa_ok=weak)                 # SNR > 20 alone
    monkeypatch.setitem(SWITCHES, "leo_fa_gate_0085", False)
    assert not analyze.strong_enough(9, 9.0, 3, 0.01, fa_ok=only_chases)        # 0071: SNR 9 < 10.5


def test_loss_cause_names_active_rule(monkeypatch):
    monkeypatch.setitem(SWITCHES, "pink_sde_gate", True); monkeypatch.setitem(SWITCHES, "leo_fa_gate", True)
    monkeypatch.setitem(SWITCHES, "leo_fa_gate_0085", False)
    h = dict(snr=12, snr_pink=12.0, sde=5, period=3.0, dur_h=2.0, leo_fa=["FA:weak"])
    w = loss_cause.limit_failures(h, 7.1, 8)
    assert w == ["LEO-Vetter false-alarm tests: FA:weak"] and not any("SDE" in x for x in w)
    monkeypatch.setitem(SWITCHES, "leo_fa_gate_0085", True)
    assert loss_cause.limit_failures(dict(h, snr_pink=7.0), 7.1, 8) == ["red-noise SNR 7.0 <= 8.0"]
