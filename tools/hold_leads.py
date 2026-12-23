"""Mark outbox packages as do-not-send, with a verdict. Usage: hold_leads.py VERDICTS.json  ({"signal_id": "verdict", ...})
Sets manifest status DO_NOT_SEND (the outbox tools only act on AWAITING_APPROVAL) and notes the verdict in reviews.reasons.
Opens the database directly: db.connect() would migrate a live database to this checkout's layout. Nothing is deleted. The old manifests and reasons go to backup/hold-<utc>/; copy them back to undo."""
import sys, json, glob, shutil, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from vic.config import ROOT, DB
import sqlite3
from vic.publish import index

V = {int(k): v for k, v in json.load(open(sys.argv[1])).items()}; now = datetime.datetime.now(datetime.timezone.utc)
bak = pathlib.Path(ROOT) / "backup" / f"hold-{now:%Y%m%dT%H%M%SZ}"; bak.mkdir(parents=True); c = sqlite3.connect(DB, timeout=120); old = {}
for p in map(pathlib.Path, sorted(glob.glob(str(pathlib.Path(ROOT) / "outbox" / "*" / "manifest.json")))):
    m = json.load(open(p)); v = V.get(m["signal_id"])
    if not v: continue
    shutil.copy2(p, bak / f"{p.parent.name}-manifest.json")
    old[m["signal_id"]] = dict(manifest_status=m["status"], reasons=c.execute("select reasons from reviews where signal_id=?", (m["signal_id"],)).fetchone()[0])
    (bak / "old.json").write_text(json.dumps(old, indent=1))
    m.update(status="DO_NOT_SEND", hold_reason=v, held=now.isoformat(timespec="seconds"))
    t = p.with_suffix(".tmp"); t.write_text(json.dumps(m, indent=1)); t.replace(p)
    c.execute("update reviews set reasons=? where signal_id=?", (f"do-not-send: {v}", m["signal_id"])); c.commit()
    print(p.parent.name, old[m["signal_id"]], "-> DO_NOT_SEND")
assert set(old) == set(V), set(V) - set(old)
index(); print("old values in", bak)
