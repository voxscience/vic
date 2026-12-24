"""DANGEROUS: empties signals and results and queues every target again, in the database of VIC_ROOT.
Was tools/reset_test.py: pytest collects *_test.py files and ran it on import, and on 2026-12-21 00:43 UTC a plain `pytest` without
VIC_ROOT emptied the live database (restored from the nightly backup). Now it runs only when called directly, never on the
live data folder, and only with --yes."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))

def main():
    from vic.config import vpath, ROOT
    import sqlite3
    if str(ROOT).rstrip("/") in ("/var/lib/vic", r"C:\Vic") or "--yes" not in _s.argv:
        raise SystemExit(f"refused: root {ROOT}; set VIC_ROOT to a test folder and pass --yes")
    c = sqlite3.connect(vpath("state/vic.db"))
    c.execute("delete from reviews"); c.execute("delete from signals"); c.execute("delete from results")   # reviews first (m0009 trigger)
    c.execute("update targets set status='QUEUED', tries=0 where status in ('DONE','CLAIMED','NODATA','ERROR')")
    c.commit()
    print(c.execute("select status,count(*) from targets group by status").fetchall())

if __name__ == "__main__":
    main()
