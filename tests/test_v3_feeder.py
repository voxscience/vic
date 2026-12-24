"""Star queue feeder (decision 0035): tiers, refill, no duplicates, and the supervisor's reaction to a short queue."""
import time
import numpy as np, pandas as pd, pytest
from vic import db, feeder
from vic.ops import probes
from vic.ops.platform import OPS

@pytest.fixture
def base(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB", tmp_path / "vic.db"); monkeypatch.setattr(db, "_migrated", False)
    return db.connect()

CFG = dict(rules_since="2026-06-01", rules_gain=0.16, rules_slow_only=True)
NONE = pd.DataFrame(dict(tic=pd.Series(dtype=int), nsec=pd.Series(dtype=float), utc=pd.Series(dtype=str)))

def pool():
    g = pd.DataFrame(dict(tic=range(1, 9), ra=10.0, dec=-20.0, n=[3, 9, 3, 3, 3, 3, 3, 3], slow=[True, True, False, False, False, True, True, True]))
    p = pd.DataFrame(dict(ID=range(1, 8), plx=10.0, e_plx=0.1, GAIAmag=[10, 13, 13, 15, 15.5, 11, 11], Tmag=[9.5, 12.5, 12.5, 14.5, 15, 10.5, 10.5],
                          Teff=5500.0, logg=[4.5, 4.5, 4.5, 4.5, 4.5, 2.5, 4.5], rad=[1, 1, 1, 1, 1, 9, 1], mass=1.0, contratio=[0, 0, 2, 0, 0, 0, 0]))
    toi = pd.DataFrame({"TIC ID": [2, 7], "TOI": [101.01, 102.01], "TFOPWG Disposition": ["PC", "FP"]})
    return feeder.build_pool(g, p, toi)

def test_tiers_leave_out_giants_and_retired_tois():
    p = pool().set_index("tic"); assert p.tier.to_dict() == {1: 1, 2: 1, 3: 2, 4: 2, 5: 2, 8: 2}
    assert p.known_toi[2] == "101.01" and (p.score >= 0).all() and p.score[4] > p.score[5]

def test_feed_takes_the_best_first_and_never_twice(base):
    p = feeder.rank(pool(), NONE, CFG); k = p.set_index("tic").key; assert set(p.tic[:2]) == {1, 2} and (k[[1, 2]] >= 1).all() and (k[[3, 4, 5, 8]] < 1).all()
    assert feeder.feed(base, p, 2) == dict(new=2, again=0) and base.execute("SELECT status, sectors, nsec FROM targets WHERE tic=2").fetchone()[:] == ("QUEUED", "", 9)
    base.execute("UPDATE targets SET priority=77 WHERE tic=1"); assert feeder.feed(base, p, 100)["new"] == 4 and feeder.feed(base, p, 100) == dict(new=0, again=0)
    assert base.execute("SELECT priority FROM targets WHERE tic=1").fetchone()[0] == pytest.approx(k[1])          # every run renews the order

def test_a_searched_star_counts_with_what_a_new_search_adds(base):
    now = time.mktime((2026, 12, 1, 0, 0, 0, 0, 0, 0)); d = lambda n, u: pd.DataFrame(dict(tic=[1], nsec=[float(n)], utc=[u])); w = lambda n, u: float(feeder.rank(pool(), d(n, u), CFG, now).set_index("tic").worth[1])
    full = float(pool().set_index("tic").score[1])
    assert w(3, "2026-07-01T00:00:00Z") == 0 and w(3, "2026-05-01T00:00:00Z") == pytest.approx(0.16 * full)         # nothing new; searched under old rules
    assert 0 < w(1, "2026-07-01T00:00:00Z") < full and w(1, "2026-11-30T00:00:00Z") == 0                             # new sectors, but not right after a search
    base.execute("INSERT INTO targets(tic, status, sectors) VALUES(1, 'DONE', '5')")
    assert feeder.feed(base, feeder.rank(pool(), d(3, "2026-07-01T00:00:00Z"), CFG, now), 100)["again"] == 0
    assert feeder.feed(base, feeder.rank(pool(), d(3, "2026-05-01T00:00:00Z"), CFG, now), 100)["again"] == 1 and base.execute("SELECT status, sectors FROM targets WHERE tic=1").fetchone()[:] == ("QUEUED", "5")

def test_score_rises_with_data_and_falls_with_noise():
    from vic import ranking as K
    s = lambda **k: float(K.score(*[[{**dict(n=5, tmag=10.5, teff=5500, rad=1, mass=1, contratio=0, host=False), **k}[x]] for x in ("n", "tmag", "teff", "rad", "mass", "contratio", "host")])[0])
    assert s(n=20) > s(n=10) > s() > s(n=2) > 0 and s() > s(tmag=13) > s(tmag=16) and s(host=True) == pytest.approx(K.HOST * s()) and s(rad=float("nan"), mass=float("nan"), teff=float("nan")) == pytest.approx(s())

def test_sectors_with_both_kinds_of_data_count_once(tmp_path, monkeypatch):
    monkeypatch.setattr(feeder, "DIR", tmp_path)
    for s, t in ((5, "7,1.0,2.0"), (30, "7,1.0,2.0"), (31, "8,1.0,2.0")): (tmp_path / f"s{s:04d}.csv").write_text(f"#TIC_ID,RA,DEC\n{t}\n")
    g = feeder.read_lists(pd.DataFrame(dict(tic=[7, 7, 9], ra=1.0, dec=2.0, sector=[30, 40, 6]))).set_index("tic")
    assert g.n.to_dict() == {7: 3, 8: 1, 9: 1} and g.slow.to_dict() == {7: True, 8: False, 9: False}

def test_stars_with_missing_files_get_another_try(base):
    for t, s, a in ((3, "", 40), (4, "", 1), (5, None, 40)): base.execute("INSERT INTO targets(tic, status, sectors, updated) VALUES(?, 'NODATA', ?, ?)", (t, s, time.time() - a * 86400))
    assert feeder.retry_nodata(base) == 1 and base.execute("SELECT tic FROM targets WHERE status='QUEUED'").fetchall()[0][0] == 3

def test_queue_probe_wants_a_day_of_work(base):
    need = int(24 * OPS["feeder"]["min_stars_per_hour"]); assert OPS["floors"]["queue_hours"] == 24 and probes.queue_depth(base)[:2] == (False, 0)
    base.executemany("INSERT INTO targets(tic, status) VALUES(?, 'QUEUED')", [(i,) for i in range(need - 1)]); assert not probes.queue_depth(base)[0]
    base.execute("INSERT INTO targets(tic, status) VALUES(?, 'QUEUED')", (need,)); assert probes.queue_depth(base)[0]

def test_short_queue_starts_the_feeder_once(base, monkeypatch):
    from vic.ops import supervisor
    cfg = dict(OPS, workers=dict(OPS["workers"], refresh=False)); s = supervisor.Supervisor(cfg=cfg)
    for _ in range(2): s.queue_result(probes.queue_depth(s.c))
    assert s.c.execute("SELECT COUNT(*) FROM jobs WHERE kind='feed' AND state='queued'").fetchone()[0] == 1 and s.due("feed", time.time())
    assert s.c.execute("SELECT COUNT(*) FROM incidents WHERE probe='queue'").fetchone()[0] == 1 and s.blocked("feed") is None
    s.c.execute("UPDATE jobs SET state='done', ended=?", (time.time(),)); s.queue_result((True, 10**6, "")); assert not s.due("feed", time.time()) and s.due("feed", time.time() + 25 * 3600)

def test_blocks_give_every_line_exactly_once():
    b = b"".join(b"%d,x%s\n" % (i, b"y" * (i % 7)) for i in range(300))
    for n in range(20, 60):
        got = b"".join(feeder.whole_lines(b[a:a + n + 40], n, a == 0) for a in range(0, len(b), n)); assert got == b, n

def test_slightly_negative_snr_counts_in_the_lowest_bin():
    from vic import numbers
    assert numbers.index(-0.0005) == 0 and numbers.index(8.5) == 3
