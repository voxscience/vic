"""B3/B4: a signal with a review cannot be deleted (37 reviews lost their source rows to a manual clean-up on 2026-12-21)."""
import sqlite3, pytest
from vic.db import connect


def test_reviewed_signal_cannot_be_deleted(tmp_path):
    c = connect(str(tmp_path / "t.db"))
    c.execute("insert into signals(id, tic, period) values (1, 5, 3.0)"); c.execute("insert into signals(id, tic, period) values (2, 5, 4.0)")
    c.execute("insert into reviews(signal_id, tic, status) values (1, 5, 'SHORTLIST')")
    with pytest.raises(sqlite3.IntegrityError):
        c.execute("delete from signals where id=1")
    c.execute("delete from signals where id=2")                                  # unreviewed: allowed
    c.execute("delete from reviews where signal_id=1"); c.execute("delete from signals where id=1")   # review first: allowed
    assert c.execute("select count(*) from signals").fetchone()[0] == 0
