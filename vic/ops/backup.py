"""Database backups: SQLite online backup (safe while workers write), checked, then copied to the backup disk.
Restores come from the newest copy that passes quick_check."""
import os, pathlib, shutil, sqlite3, time
from ..config import DB, STATE
from .platform import OPS

PREFIX = "vic-v3-"

def directory(): return pathlib.Path(OPS["backup"]["dir"])

def check(path, full=False):
    try:
        c = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=60)
        try: r = [x[0] for x in c.execute("PRAGMA integrity_check" if full else "PRAGMA quick_check").fetchmany(5)]
        finally: c.close()
        return r == ["ok"], "; ".join(r)[:300]
    except sqlite3.OperationalError as e:
        if "locked" in str(e) or "busy" in str(e): return None, str(e)         # could not tell
        return False, str(e)
    except sqlite3.DatabaseError as e:
        return False, str(e)

def make(dest=None, keep=None, db=DB):
    dest = pathlib.Path(dest or directory()); keep = keep or OPS["backup"]["keep"]
    dest.mkdir(parents=True, exist_ok=True)
    tmp = STATE / "backup.tmp.db"; tmp.unlink(missing_ok=True)
    s, d = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=120), sqlite3.connect(tmp)
    try: s.backup(d, pages=4000, sleep=0.02); d.execute("PRAGMA journal_mode=DELETE")
    finally: d.close(); s.close()
    ok, msg = check(tmp)
    if not ok: tmp.unlink(missing_ok=True); raise RuntimeError(f"backup failed its check: {msg}")
    out = dest / f"{PREFIX}{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.db"; part = out.with_suffix(".part")
    shutil.copyfile(tmp, part)
    if part.stat().st_size != tmp.stat().st_size: raise RuntimeError("backup copy is incomplete")
    os.replace(part, out); tmp.unlink()
    for old in sorted(dest.glob(PREFIX + "*.db"))[:-keep]: old.unlink()        # only files this module wrote
    return out

def newest(dest=None):
    for p in sorted(pathlib.Path(dest or directory()).glob(PREFIX + "*.db"), reverse=True):
        if check(p)[0]: return p
    return None

def restore(dest=None, db=DB):
    """Replace the database with the newest good backup. The damaged files are kept beside it. Workers must be stopped."""
    src = newest(dest)
    if src is None: raise RuntimeError("no good backup found")
    tag = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()); new = db.with_name("restore.tmp.db")
    shutil.copyfile(src, new)
    if not check(new)[0]: raise RuntimeError("copied backup failed its check")
    for suffix in ("", "-wal", "-shm"):
        p = pathlib.Path(str(db) + suffix)
        if p.exists(): os.replace(p, f"{db}.corrupt-{tag}{suffix}")
    os.replace(new, db)
    return src

if __name__ == "__main__":
    from .store import Heart
    print("backup:", make(), flush=True); Heart().beat("done", force=True)
