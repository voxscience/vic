"""Decision 0109: a star's newest search supersedes the earlier signals it did not reproduce, and their reviews."""
import sqlite3
from vic.db import m0010_supersede, supersede

def db():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE signals(id INTEGER PRIMARY KEY AUTOINCREMENT, tic INTEGER, kind TEXT, period REAL, verdict TEXT)")
    c.execute("CREATE TABLE reviews(signal_id INTEGER PRIMARY KEY, tic INTEGER, status TEXT)")
    m0010_supersede(c); m0010_supersede(c)                      # idempotent
    return c

def put(c, tic, P, v): return c.execute("INSERT INTO signals(tic,kind,period,verdict) VALUES(?,?,?,?)", (tic, "periodic", P, v)).lastrowid

def test_re_search_supersedes_non_reproduced_rows_and_reviews():
    c = db()
    a = put(c, 7, 3.0, "CANDIDATE"); b = put(c, 7, 5.0, "WEAK"); o = put(c, 8, 3.0, "CANDIDATE")
    c.execute("INSERT INTO reviews(signal_id,tic,status) VALUES(?,?,?)", (a, 7, "SHORTLIST")); c.execute("INSERT INTO reviews(signal_id,tic,status) VALUES(?,?,?)", (o, 8, "STRONG"))
    n = put(c, 7, 3.0001, "CANDIDATE")                          # the new search: a slightly different row
    assert supersede(c, 7, [n], run_id=99) == (2, 1)
    rows = {i: (v, sv, r) for i, v, sv, r in c.execute("SELECT id, verdict, superseded_verdict, superseded_run FROM signals")}
    assert rows[a] == ("SUPERSEDED", "CANDIDATE", 99) and rows[b] == ("SUPERSEDED", "WEAK", 99)
    assert rows[n] == ("CANDIDATE", None, None) and rows[o] == ("CANDIDATE", None, None)       # new row and other star untouched
    rv = {i: (s, ss) for i, s, ss in c.execute("SELECT signal_id, status, superseded_status FROM reviews")}
    assert rv[a] == ("SUPERSEDED", "SHORTLIST") and rv[o] == ("STRONG", None)

def test_reproduced_row_stays_current_with_its_review():
    c = db(); a = put(c, 7, 3.0, "CANDIDATE"); c.execute("INSERT INTO reviews(signal_id,tic,status) VALUES(?,?,?)", (a, 7, "OUTBOX"))
    assert supersede(c, 7, [a], run_id=5) == (0, 0)             # decision 0047 reuse: same id kept
    assert c.execute("SELECT verdict FROM signals WHERE id=?", (a,)).fetchone()[0] == "CANDIDATE"
    assert c.execute("SELECT status FROM reviews WHERE signal_id=?", (a,)).fetchone()[0] == "OUTBOX"

def test_second_supersede_keeps_first_history():
    c = db(); a = put(c, 7, 3.0, "CANDIDATE"); n1 = put(c, 7, 3.1, "CANDIDATE")
    supersede(c, 7, [n1], run_id=1); n2 = put(c, 7, 3.2, "KNOWN")
    assert supersede(c, 7, [n2], run_id=2) == (1, 0)            # only n1 newly superseded
    assert c.execute("SELECT superseded_verdict, superseded_run FROM signals WHERE id=?", (a,)).fetchone() == ("CANDIDATE", 1)
    assert c.execute("SELECT superseded_run FROM signals WHERE id=?", (n1,)).fetchone()[0] == 2

def test_empty_search_supersedes_everything_of_the_star():
    c = db(); put(c, 7, 3.0, "CANDIDATE")
    assert supersede(c, 7, [], run_id=3) == (1, 0)
