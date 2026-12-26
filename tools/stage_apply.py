"""Apply the staged v5.2 update to the live root (decision 0109; docs/HUNT_READINESS.md section 5). Default is a read-only check;
`--apply` changes the live root and is run only with R Carter's approval.

  python tools/stage_apply.py STAGED_ROOT            check: is the live database still the one the stage was copied from?
  python tools/stage_apply.py STAGED_ROOT --apply    stop the service, back up, swap in the staged database, copy new packages,
                                                     retire superseded packages, start the service

Check: the staged copy records the live database's row counts and highest ids at copy time (state/stage_origin.json, written by
~/m3/stage52_prep.sh). Live must still match (the freeze stops hunt, review, deep and feed). Any difference means the live
database moved, and the swap would lose it: the check fails and nothing is applied."""
import sys, json, sqlite3, pathlib, shutil, subprocess, time

LIVE = pathlib.Path("/var/lib/vic")
TABLES = ("signals", "reviews", "targets", "tces", "results")


def fingerprint(db):
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True); out = {}
    for t in TABLES:
        try:
            n, mx = c.execute(f"SELECT count(*), max(rowid) FROM {t}").fetchone(); out[t] = [n, mx]
        except sqlite3.OperationalError:
            out[t] = None
    out["targets_by_status"] = dict(c.execute("SELECT status, count(*) FROM targets GROUP BY 1").fetchall())
    out["reviews_by_status"] = dict(c.execute("SELECT status, count(*) FROM reviews GROUP BY 1").fetchall())
    return out


def check(stage):
    origin = json.loads((stage / "state" / "stage_origin.json").read_text())
    now = fingerprint(LIVE / "state" / "vic.db")
    diff = {k: (origin["fingerprint"].get(k), now.get(k)) for k in now if origin["fingerprint"].get(k) != now.get(k)}
    print(f"staged copy taken {origin['utc']} from release {origin['release']}")
    print("live database unchanged since the copy" if not diff else f"LIVE DATABASE CHANGED since the copy: {json.dumps(diff)[:600]}")
    return not diff, origin


def superseded_packages(stage):
    c = sqlite3.connect(f"file:{stage}/state/vic.db?mode=ro", uri=True)
    return [(sid, pkg) for sid, pkg in c.execute("SELECT signal_id, package FROM reviews WHERE status='SUPERSEDED' AND package IS NOT NULL")]


def main():
    stage = pathlib.Path(sys.argv[1]); apply = "--apply" in sys.argv
    ok, origin = check(stage)
    sup = superseded_packages(stage)
    live_pk = {p.name for p in (LIVE / "outbox").iterdir()} if (LIVE / "outbox").exists() else set()
    new_pk = [p for p in (stage / "outbox").iterdir() if p.name not in live_pk] if (stage / "outbox").exists() else []
    retire = [pathlib.Path(p).name for _, p in sup if pathlib.Path(p).name in live_pk]
    print(f"packages: {len(new_pk)} new from the staged run; {len(retire)} live packages of superseded reviews to retire")
    if not apply: return 0 if ok else 1
    if not ok: sys.exit("not applied: the live database changed since the staged copy")
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()); bk = LIVE / "backup" / f"pre-stage52-{ts}"
    bk.mkdir(parents=True)
    subprocess.run(["sudo", "-n", "systemctl", "stop", "vic"], check=True)
    try:
        sqlite3.connect(f"file:{LIVE}/state/vic.db?mode=ro", uri=True).execute(f"VACUUM INTO '{bk}/vic.db'")
        shutil.make_archive(str(bk / "outbox"), "gztar", LIVE, "outbox")
        for ext in ("-wal", "-shm"):
            (LIVE / "state" / f"vic.db{ext}").unlink(missing_ok=True)
        sqlite3.connect(f"file:{stage}/state/vic.db?mode=ro", uri=True).execute(f"VACUUM INTO '{LIVE}/state/vic.db.new'")
        n = sqlite3.connect(LIVE / "state" / "vic.db.new")      # the stage held the live queue aside: give it back
        held = n.execute("UPDATE targets SET status='QUEUED' WHERE status='HOLD_STAGE'").rowcount; n.commit(); n.close()
        print(f"{held} held stars returned to the queue")
        (LIVE / "state" / "vic.db.new").replace(LIVE / "state" / "vic.db")
        for p in new_pk: shutil.copytree(p, LIVE / "outbox" / p.name) if p.is_dir() else shutil.copy2(p, LIVE / "outbox" / p.name)
        (LIVE / "outbox-retired").mkdir(exist_ok=True)
        for name in retire:
            dst = LIVE / "outbox-retired" / name; shutil.move(str(LIVE / "outbox" / name), dst)
            (dst / "RETIRED.md").write_text(f"Retired {ts}: superseded by the v5.2 re-search of its star (decision 0109).\n") if dst.is_dir() else None
    finally:
        subprocess.run(["sudo", "-n", "systemctl", "start", "vic"], check=False)
    print(f"applied; backup {bk}")


if __name__ == "__main__":
    sys.exit(main())
