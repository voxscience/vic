"""Decision 0047: an identical re-detection reuses the stored signal row; any difference writes a new one."""
import sqlite3
from vic.hunt import same_signal

def db():
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE signals(id INTEGER PRIMARY KEY AUTOINCREMENT, tic INTEGER, kind TEXT, period REAL, t0 REAL, dur_h REAL, "
              "depth_ppm REAL, snr REAL, known TEXT, verdict TEXT, flags TEXT)")
    return c

S = dict(kind="periodic", period=11.95580123456789, t0=2459000.123456789, dur_h=3.1, depth_ppm=614.2, snr=15.83, known=None,
         verdict="CANDIDATE", flags=None)

def put(c, tic, s): return c.execute("INSERT INTO signals(tic,kind,period,t0,dur_h,depth_ppm,snr,known,verdict,flags) VALUES(?,?,?,?,?,?,?,?,?,?)",
                                     (tic, s["kind"], s["period"], s["t0"], s["dur_h"], s["depth_ppm"], s["snr"], s["known"], s["verdict"], s["flags"])).lastrowid

def test_identical_reuses_newest_row():
    c = db(); put(c, 7, S); i = put(c, 7, S)
    assert same_signal(c, 7, dict(S)) == i

def test_numpy_floats_match():
    import numpy as np
    c = db(); i = put(c, 7, S)
    assert same_signal(c, 7, {k: (np.float64(v) if isinstance(v, float) else v) for k, v in S.items()}) == i

def test_any_difference_is_new():
    c = db(); put(c, 7, S)
    assert same_signal(c, 8, dict(S)) is None                                   # other star
    for k, v in (("snr", 15.830001), ("period", 11.9558012345679), ("dur_h", 3.2), ("verdict", "WEAK"),
                 ("known", "TOI 1.01"), ("flags", "instrument-event-window"), ("t0", 2459000.1234568)):
        assert same_signal(c, 7, dict(S, **{k: v})) is None, k

def test_empty_known_and_flags_equal_none():
    c = db(); i = put(c, 7, dict(S, known="", flags=""))
    assert same_signal(c, 7, dict(S)) == i
