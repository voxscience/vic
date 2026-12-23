"""Decision 0044: lanes split the queue without overlap, and each lane re-queues only its own claims."""
import sqlite3
from vic import hunt


def test_shard_partitions_queue_and_requeue(monkeypatch):
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE targets(tic INTEGER PRIMARY KEY, status TEXT)")
    c.executemany("INSERT INTO targets VALUES(?, 'QUEUED')", [(t,) for t in range(1, 101)])
    seen = []
    monkeypatch.setattr(hunt, "LANES", 2)
    for lane in (0, 1):
        monkeypatch.setattr(hunt, "LANE", lane)
        rows = [r[0] for r in c.execute(f"SELECT tic FROM targets WHERE status='QUEUED' AND {hunt.SHARD}", hunt.shard())]
        assert len(rows) == 50 and all(t % 2 == lane for t in rows)
        seen += rows
    assert sorted(seen) == list(range(1, 101))
    c.execute("UPDATE targets SET status='CLAIMED'")
    monkeypatch.setattr(hunt, "LANE", 1)
    c.execute(f"UPDATE targets SET status='QUEUED' WHERE status='CLAIMED' AND {hunt.SHARD}", hunt.shard())
    assert c.execute("SELECT count(*) FROM targets WHERE status='CLAIMED'").fetchone()[0] == 50
    monkeypatch.setattr(hunt, "LANES", 1)
    assert len(c.execute(f"SELECT tic FROM targets WHERE {hunt.SHARD}", hunt.shard()).fetchall()) == 100
