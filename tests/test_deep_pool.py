"""Decision 0045: deep checks in a process pool store the same outcome per lead as the serial path, and leave no process behind.
Runs in a child Python with VIC_ROOT set to its own temporary folder: it writes to the database, and must never touch the
folder the test run itself uses (2026-12-21: an earlier version emptied a gate's trial database)."""
import json, os, subprocess, sys, pathlib

CHILD = r'''
import json, multiprocessing as mp
from vic import deep
from vic.config import STATE
from vic.db import connect
from vic.ops.platform import OPS
STATE.mkdir(parents=True, exist_ok=True)
(STATE / "known.csv").write_text("label,disp,tic,period,epoch,dur_h\nTOI-1.01,PC,1,1.0,2459000.0,2.0\n")
def setup():
    c = connect()
    c.execute("DELETE FROM reviews"); c.execute("DELETE FROM signals")
    for sid in (1, 2, 3):          # a fit that is not JSON makes run_one fail at once, the same way in either path
        c.execute("INSERT INTO signals(id, tic, snr) VALUES(?,?,?)", (sid, 100 + sid, 10.0 + sid))
        c.execute("INSERT INTO reviews(signal_id, tic, status, fit, package) VALUES(?,?,?,?,?)", (sid, 100 + sid, "SHORTLIST", "not json", "/nonexistent"))
    return c
def outcome(c):
    return {sid: json.loads(d)["error"].strip().splitlines()[-1] for sid, d in c.execute("SELECT signal_id, deep FROM reviews ORDER BY signal_id")}
if __name__ == "__main__":
    OPS["deep"] = {"workers": 1}; c = setup(); deep.run(); serial = outcome(c)
    OPS["deep"] = {"workers": 2}; c = setup(); deep.run(); pooled = outcome(c)
    print("RESULT", json.dumps(dict(serial=serial, pooled=pooled, alive=len([p for p in mp.active_children() if p.is_alive()]))))
'''


def test_pool_matches_serial(tmp_path):
    root = tmp_path / "root"; root.mkdir()
    script = tmp_path / "child.py"; script.write_text(CHILD)
    env = dict(os.environ, VIC_ROOT=str(root), PYTHONPATH=str(pathlib.Path(__file__).resolve().parents[1]))
    env.pop("VIC_FILE_CACHE", None)
    out = subprocess.run([sys.executable, "-W", "ignore", str(script)], env=env, capture_output=True, text=True, timeout=300)
    line = [l for l in out.stdout.splitlines() if l.startswith("RESULT ")]
    assert line, out.stdout[-2000:] + out.stderr[-2000:]
    r = json.loads(line[0][7:])
    assert r["serial"] == r["pooled"] and len(r["pooled"]) == 3 and all("JSONDecodeError" in v for v in r["pooled"].values())
    assert r["alive"] == 0
