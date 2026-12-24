"""L43: one scorecard per star and period; an object whose searches disagree takes the lowest tier and is marked unstable."""
import pathlib
SRC = (pathlib.Path(__file__).resolve().parents[1] / "tools" / "evidence_standard.py").read_text()
ns = {}; exec(SRC[SRC.index("def dedupe"):SRC.index("cards = dedupe(cards)")], ns); dedupe = ns["dedupe"]

def card(tic, P, sid, tier): return dict(tic=tic, period=P, signal_id=sid, tier=tier)

def test_duplicates_collapse_and_take_lowest_tier():
    out = dedupe([card(1, 10.0, 5, "GOLD"), card(1, 10.0001, 9, "GOLD"), card(2, 5.0, 3, "GOLD"), card(2, 5.0, 7, "BRONZE"), card(2, 7.0, 8, "SILVER")])
    by = {(x["tic"], round(x["period"])): x for x in out}
    assert len(out) == 3
    assert by[(1, 10)]["tier"] == "GOLD" and by[(1, 10)]["signal_id"] == 9 and by[(1, 10)]["duplicates"] == [5] and not by[(1, 10)]["tier_unstable"]
    assert by[(2, 5)]["tier"] == "BRONZE" and by[(2, 5)]["tier_unstable"] and by[(2, 7)]["tier"] == "SILVER"
