"""Cutover helper: bring a fresh copy of the v2 database to v3.

  python tools/cutover_merge.py <fresh copy of the v2 database> <v3 shadow database>

Works only on the first file: migrates it, adds the truth-campaign results that the shadow database has collected, and puts
stars that v2 gave up on (ERROR, and NODATA, which v2 also used for archive outages) back in the queue."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys
from vic.db import connect

def cols(c, db, t): return [r[1] for r in c.execute(f"PRAGMA {db}.table_info({t})")]
def copy(c, table, where, shift=None):
    """Append shadow rows; shift: {column: offset} for renumbered ids."""
    names = [x for x in cols(c, "main", table) if x in cols(c, "old", table)]; shift = shift or {}
    expr = ",".join(f"{x}+{shift[x]}" if x in shift else x for x in names)
    return c.execute(f"INSERT INTO main.{table}({','.join(names)}) SELECT {expr} FROM old.{table} WHERE {where}").rowcount

def merge(fresh, shadow):
    c = connect(fresh); c.execute("ATTACH ? AS old", (str(shadow),)); top = lambda t: c.execute(f"SELECT coalesce(MAX(id),0) FROM main.{t}").fetchone()[0]
    if c.execute("SELECT COUNT(*) FROM main.truth_copies").fetchone()[0]: raise SystemExit("already merged")
    prod = "run_id IN (SELECT run_id FROM old.runs WHERE kind='truth' AND dev=0)"; i0, t0 = top("injections"), top("tces"); n = {}
    c.execute("BEGIN IMMEDIATE")
    n["runs"] = copy(c, "runs", "kind='truth' AND dev=0")
    n["injections"] = copy(c, "injections", prod, dict(id=i0)); n["truth_copies"] = copy(c, "truth_copies", prod)
    n["tces"] = copy(c, "tces", prod, dict(id=t0, injection_id=i0))
    n["leo_metrics"] = copy(c, "leo_metrics", f"tce_id IN (SELECT id FROM old.tces WHERE {prod})", dict(tce_id=t0))
    n["requeued"] = c.execute("UPDATE main.targets SET status='QUEUED' WHERE status IN ('ERROR','NODATA','CLAIMED')").rowcount
    n["reviews retried"] = c.execute("DELETE FROM main.reviews WHERE status='ERROR'").rowcount
    c.execute("INSERT INTO main.incidents(utc, probe, severity, action, result) VALUES(strftime('%Y-%m-%dT%H:%M:%SZ','now'),'cutover','info','v2 database taken over',?)", (str(n),))
    c.execute("COMMIT"); c.execute("DETACH old"); c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    ok = c.execute("PRAGMA quick_check").fetchone()[0]; c.close()
    if ok != "ok": raise SystemExit(f"quick_check: {ok}")
    return n

if __name__ == "__main__": print(merge(sys.argv[1], sys.argv[2]))
