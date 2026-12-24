"""v3 measurement (decision 0011): crash fix, injections, scrambles, recovery criterion, taxonomy, number tables."""
import numpy as np, pytest
from vic import measure, numbers, vet, analyze, config
from vic.db import connect

def lc(nsec=3, n=2000, seed=0):
    r = np.random.default_rng(seed); t, sec = [], []
    for s in range(nsec):
        a = np.arange(n) * (27.0 / n); a = a[(a < 12.5) | (a > 14)]; t.append(a + 27.4 * s); sec.append(np.full(len(a), s + 1))
    t = np.concatenate(t); z = np.zeros(len(t))
    return dict(t=t, f=1 + r.normal(0, 1e-4, len(t)), e=np.full(len(t), 1e-4), cx=z.copy(), cy=z.copy(), sector=np.concatenate(sec), meta={}, n2min=nsec, nffi=0)

# ---------- the "zero-size array to reduction operation minimum" crash ----------
def test_single_events_on_fully_masked_light_curve():
    e = np.empty(0)
    assert list(vet.single_events(dict(t=e, r=e, sig=e, sector=e, cx=e, cy=e), 15.0)) == []

def test_analyze_star_whose_every_point_is_masked(monkeypatch):
    """A known object that is in transit all the time leaves nothing to search: a note, not an exception."""
    t = np.arange(0, 20, 10 / 1440); z = np.zeros(len(t))
    d = dict(t=t, r=z.copy(), sig=np.full(len(t), 1e-4), sector=np.ones(len(t)), cx=z.copy(), cy=z.copy())
    known = [dict(toi="TOI-1.01", period=0.5, epoch=2457000.0, dur_h=12.0)]
    res, sigs, _ = analyze.analyze(1, d, {}, dict(rad=1.0, teff=5700), known)
    assert sigs == [] and "masked_out" in res["note"]

# ---------- injections and scrambles ----------
def test_injection_is_reproducible_and_has_three_transits():
    x = lc(); a, p = measure.inject(x, 1.0, 5700, 7, 0); b, q = measure.inject(x, 1.0, 5700, 7, 0); _, r = measure.inject(x, 1.0, 5700, 7, 1)
    assert p == q and np.array_equal(a["f"], b["f"]) and r["period"] != p["period"]
    assert p["n_in_data"] >= 3 and 0.5 <= p["rp_re"] <= 16 and 0 <= p["b"] <= 1 and p["period"] <= p["span_d"] / 2
    inn = measure.in_transit(x["t"], p["period"], p["t0"] - 2457000.0, p["dur_h"] / 24 + 0.2)
    assert np.array_equal(a["f"][~inn], x["f"][~inn]) and (a["f"] / x["f"]).min() < 1

def test_scramble_keeps_every_point_and_never_repeats():
    for nsec in (1, 2, 3, 5):
        x = lc(nsec); seen = set()
        for k in range(min(measure.n_scrambles(x), 30)):
            s = measure.scramble(x, 5, k)
            assert np.allclose(np.sort(s["f"]), np.sort(x["f"])) and (np.diff(s["t"]) >= 0).all(); seen.add(s["f"].tobytes())
        assert x["f"].tobytes() not in seen
        if nsec <= 3: assert len(seen) == min(measure.n_scrambles(x), 30) and measure.scramble(x, 5, measure.n_scrambles(x)) is None

def test_scramble_destroys_a_period():
    x = lc(2); P = 5.3; x["f"][np.abs((x["t"] - 1 + P / 2) % P - P / 2) < 0.08] -= 0.01
    dips = lambda y: np.ptp(((y["t"][y["f"] < 0.995] - 1) / P + 0.5) % 1)
    assert dips(x) < 0.05 < dips(measure.scramble(x, 3, 1))

# ---------- recovery ----------
PAR = dict(period=10.0, t0=2459000.0, dur_h=4.8, span_d=700.0)
@pytest.mark.parametrize("P,dt,label", [(10.0, 0, "P"), (10.0 * (1 + 0.9 * 0.2 / 700), 0, "P"), (10.0 * (1 + 1.2 * 0.2 / 700), 0, None),
                                        (10.0, 0.11, None), (5.0, 0, "P/2"), (20.0, 10.0, "2P"), (30.0, 0, "3P"), (10 / 3, 0, "P/3"), (7.0, 0, None)])
def test_recovery_by_phase_drift(P, dt, label):
    m = measure.compare(PAR, P, 2459000.0 + dt); assert (m[0] if m else None) == label

def sig(**k): return dict(dict(kind="periodic", period=10.0, t0=2459000.0, rank=1, verdict="CANDIDATE", snr=12.0, sde=15.0, flags=""), **k)
@pytest.mark.parametrize("sigs,peak,ntr,want", [
    ([sig()], None, 5, "recovered"), ([sig(verdict="WEAK", flags="odd-even")], None, 5, "vetted_out:odd-even"), ([sig(verdict="WEAK", snr=8.0)], None, 5, "below_threshold"),
    ([sig(period=20.0)], None, 5, "alias:2P"), ([], None, 2, "masked_out"), ([], dict(period=10.0, snr=6.0, sde=5.0), 5, "below_threshold"),
    ([], dict(period=3.3, snr=6.0, sde=5.0), 5, "no_detection"), ([sig(period=20.0), sig(rank=2)], None, 5, "recovered")])
def test_miss_taxonomy(sigs, peak, ntr, want):
    r = measure.classify(PAR, sigs, peak, ntr); assert r["outcome"] == want and r["recovered"] == int(want.split(":")[0] in ("recovered", "vetted_out") or (want == "below_threshold" and bool(sigs)))

# ---------- numbers ----------
def test_tables(tmp_path):
    c = connect(tmp_path / "x.db")
    c.execute("INSERT INTO runs(run_id, kind, dev) VALUES('r','truth',0),('d','truth',1)")
    for run, s, o in (("r", 9.5, "recovered"), ("r", 9.6, "no_detection"), ("r", 50, "recovered"), ("d", 9.5, "recovered")):
        c.execute("INSERT INTO injections(run_id, dist, exp_snr, outcome, recovered) VALUES(?,'leo',?,?,?)", (run, s, o, int(o == "recovered")))
    C = {r["snr"]: r for r in numbers.completeness(c)}
    assert C["9-10"]["injected"] == 2 and C["9-10"]["C"] == 0.5 and C["30-100"]["C"] == 1.0          # dev run left out
    for k in range(4): c.execute("INSERT INTO truth_copies(tic, method, k, run_id) VALUES(1,'scramble',?,'r')", (k,))
    c.execute("INSERT INTO tces(run_id, source, snr, verdict) VALUES('r','scramble',9.2,'CANDIDATE'),('r','scramble',9.3,'WEAK')")
    e = numbers.escapes(c, "scramble"); b = [x for x in e["bins"] if x["snr"] == "9-10"][0]
    assert e["copies"] == 4 and b["candidates"] == 1 and b["tces"] == 2 and b["per_1000"] == 250
    rows = [dict(snr=9.4, cls="new")] * 8 + [dict(snr=9.4, cls="known")] * 2
    r = [x for x in numbers.reliability(rows, e, 4) if x["snr"] == "9-10"][0]
    assert r["known"] == 2 and r["new"] == 8 and r["expected_false"] == 1 and r["R_FA"] == 0.9 and r["R_FA_lo"] < 0.9

def test_vetted_tier(tmp_path):
    c = connect(tmp_path / "x.db"); ins = lambda *v: c.execute("INSERT INTO signals(id,tic,kind,period,snr,sde,known,verdict,flags) VALUES(?,?,'periodic',?,?,20,?,?,?)", v)
    ins(1, 1, 5.0, 12, None, "CANDIDATE", ""); ins(2, 1, 5.0001, 12, None, "CANDIDATE", "")       # searched twice: counts once
    ins(3, 2, 3.0, 12, None, "CANDIDATE", ""); ins(4, 3, 3.0, 12, "TOI-9.01", "KNOWN", "")
    ins(5, 4, 3.0, 12, "TOI-8.01 [FP: known false positive]", "KNOWN", ""); ins(6, 5, 3.0, 12, "TOI-7.01", "KNOWN", "odd-even"); ins(7, 6, 3.0, 12, None, "WEAK", "centroid")
    c.execute("INSERT INTO reviews(signal_id, status) VALUES(3,'REJECTED')")
    assert [(r["signal_id"], r["cls"]) for r in numbers.vetted(c)] == [(4, "known"), (2, "new")]

def test_flag_cost_table():
    import importlib.util, pathlib
    s = importlib.util.spec_from_file_location("fc", pathlib.Path(config.CODE) / "tools" / "flag_cost.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    tot, t = m.table([("inject", "a"), ("inject", "a,b"), ("inject", ""), ("scramble", "b")], 1); t = {r["flag"]: r for r in t}
    assert tot == dict(inject=3, scramble=1) and t["a"]["inject_any"] == 2 and t["a"]["inject_only"] == 1 and t["b"]["scramble_only"] == 1 and t["(any)"]["inject_any"] == 2

# ---------- LEO shadow metrics ----------
def test_leo_backlog_never_blocks_the_hunt(tmp_path):
    from vic import leo
    c = connect(tmp_path / "x.db"); p = leo.Pool(c, procs=1, max_pending=0, block=False)
    p.submit(7, dict(tic=1, rank=1), 1.0, 5700); assert c.execute("SELECT error FROM leo_metrics WHERE tce_id=7").fetchone()[0] == "skipped: backlog"

def test_leo_metrics_accept_a_planet_and_flag_an_eclipsing_binary():
    pytest.importorskip("leo_vetter"); from vic import leo
    r = np.random.default_rng(3); t = np.arange(0, 80, 10 / 1440); P, D = 6.1, 0.125; s = np.full(len(t), 2e-4)
    ph = lambda f0: np.abs(((t - 2.0) / P - f0 + 0.5) % 1 - 0.5) * P < D / 2
    y = r.normal(0, 2e-4, len(t)); y[ph(0)] -= 1.5e-3; star = leo.star_dict(1.0, 5700)
    m, fa, fp, why = leo.compute(1, 1, t, y, s, P, 2.0, D, star)
    assert m["MES"] > 10 and not fp, why
    y[ph(0.5)] -= 1.0e-3; _, _, fp, why = leo.compute(1, 1, t, y, s, P, 2.0, D, star)
    assert fp and "FP:secondary" in why

def test_cutover_merge_renumbers_and_requeues(tmp_path):
    import importlib.util, pathlib
    s = importlib.util.spec_from_file_location("cm", pathlib.Path(config.CODE) / "tools" / "cutover_merge.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    a, b = connect(tmp_path / "v2.db"), connect(tmp_path / "v3.db")
    for c in (a, b): c.execute("INSERT INTO injections(id, run_id, tic) VALUES(1,'h',1)"); c.execute("INSERT INTO targets(tic, status) VALUES(1,'ERROR'),(2,'DONE')")
    b.execute("INSERT INTO runs(run_id, kind, dev) VALUES('t','truth',0),('dev','truth',1)")
    b.execute("INSERT INTO injections(id, run_id, tic) VALUES(2,'t',5),(3,'dev',5)"); b.execute("INSERT INTO tces(id, run_id, injection_id) VALUES(7,'t',2),(8,'dev',3)")
    b.execute("INSERT INTO leo_metrics(tce_id, fa) VALUES(7,1),(8,1)"); b.execute("INSERT INTO truth_copies(tic, method, k, run_id) VALUES(5,'inject',0,'t')")
    a.execute("INSERT INTO injections(id, run_id, tic) VALUES(9,'h',1)"); a.close(); b.close()
    n = m.merge(tmp_path / "v2.db", tmp_path / "v3.db"); c = connect(tmp_path / "v2.db")
    assert n["tces"] == 1 and c.execute("SELECT i.tic, l.fa FROM tces t JOIN injections i ON i.id=t.injection_id JOIN leo_metrics l ON l.tce_id=t.id").fetchall() == [(5, 1)]
    assert dict(c.execute("SELECT tic, status FROM targets").fetchall()) == {1: "QUEUED", 2: "DONE"}
