"""Staged v5.2 update report (decision 0109): for every star re-searched in the staged root, what the live database holds now
versus what the staged copy holds after the v5.2 search, review and deep stage. Read-only on both databases.
  python tools/stage_report.py STAGED_ROOT [LIVE_DB]"""
import sys, sqlite3, collections

STAGE = sys.argv[1]; LIVE = sys.argv[2] if len(sys.argv) > 2 else "/var/lib/vic/state/vic.db"
ro = lambda p: sqlite3.connect(f"file:{p}?mode=ro", uri=True)
s, l = ro(f"{STAGE}/state/vic.db"), ro(LIVE)
RANK = ["STRONG", "OUTBOX", "SHORTLIST", "UPDATE", "CAUTION", "CHECK_PRIOR", "INCOMPLETE", "DEMOTED", "REJECTED"]


def best(c, tic, current_only):
    """Best (highest-ranked) review status and the CANDIDATE/KNOWN periodic signals of a star."""
    w = " AND s.verdict IS NOT 'SUPERSEDED'" if current_only else ""
    rv = [r[0] for r in c.execute(f"SELECT r.status FROM reviews r JOIN signals s ON s.id=r.signal_id WHERE r.tic=? AND r.status IS NOT 'SUPERSEDED'{w}", (tic,))]
    rv = sorted(rv, key=lambda x: RANK.index(x) if x in RANK else 99)
    sg = [(round(p, 5), v) for p, v in c.execute(f"SELECT s.period, s.verdict FROM signals s WHERE s.tic=? AND s.kind='periodic' AND s.verdict IN ('CANDIDATE','KNOWN'){w}", (tic,))]
    return (rv[0] if rv else ("CANDIDATE, not reviewed" if any(v == "CANDIDATE" for _, v in sg) else "no candidate")), sg


staged = set(r[0] for r in s.execute("SELECT DISTINCT tic FROM signals WHERE superseded_run IS NOT NULL"))
newrun = {r[0] for r in s.execute("SELECT run_id FROM runs WHERE kind='hunt'")} - {r[0] for r in l.execute("SELECT run_id FROM runs WHERE kind='hunt'")}
q = ",".join("?" * len(newrun)) or "NULL"
staged |= {r[0] for r in s.execute(f"SELECT DISTINCT tic FROM signals WHERE run_id IN ({q})", sorted(newrun))}
trans = collections.Counter(); rows = []
for tic in sorted(staged):
    a, sa = best(l, tic, False); b, sb = best(s, tic, True)
    trans[(a, b)] += 1
    if a != b and (a in RANK[:4] or b in RANK[:4]): rows.append((tic, a, b, sa, sb))
print(f"# Staged v5.2 update: {len(staged)} stars re-searched\n")
nsig = s.execute("SELECT count(*) FROM signals WHERE superseded_run IS NOT NULL").fetchone()[0]
nrev = s.execute("SELECT count(*) FROM reviews WHERE status='SUPERSEDED'").fetchone()[0]
print(f"Superseded in the staged copy: {nsig} signals, {nrev} reviews.\n")
print("| live (best status of the star) | staged v5.2 | stars |\n|---|---|---|")
for (a, b), n in sorted(trans.items(), key=lambda kv: -kv[1]): print(f"| {a} | {b} | {n} |")
print(f"\n## Stars whose status changes at or into the top four ({', '.join(RANK[:4])})\n")
print("| TIC | live | staged v5.2 | live CANDIDATE/KNOWN periods | staged periods |\n|---|---|---|---|---|")
for tic, a, b, sa, sb in rows: print(f"| {tic} | {a} | {b} | {', '.join(str(p) for p, _ in sa)} | {', '.join(str(p) for p, _ in sb)} |")
