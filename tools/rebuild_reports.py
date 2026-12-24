"""Trust test B3: re-render REPORT.md of every stored package from the stored review fit, reasons and signal row (vic.review.
render_report), so a report-format fix reaches packages written before it (L-lesson: fixing code does not fix stored outputs).
Only REPORT.md is rewritten; the previous file is kept as REPORT.md.before-<commit>. Runs on any root; on the live root only as a
release step. Usage: rebuild_reports.py [--dry-run]"""
import sys, json, glob, sqlite3, subprocess, pathlib as _p
sys.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import ROOT                                        # noqa: E402
from vic.review import render_report                               # noqa: E402

dry = "--dry-run" in sys.argv
commit = subprocess.run(["git", "-C", str(_p.Path(__file__).resolve().parents[1]), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
c = sqlite3.connect(f"file:{ROOT / 'state' / 'vic.db'}?mode=ro", uri=True)
cols = [r[1] for r in c.execute("PRAGMA table_info(signals)")]
n = changed = skipped = 0; stale = []
for mf in sorted(glob.glob(str(ROOT / "outbox" / "*" / "manifest.json"))):
    pkg = _p.Path(mf).parent; sid = json.load(open(mf))["signal_id"]; n += 1
    r = c.execute("SELECT tic, reasons, fit FROM reviews WHERE signal_id=?", (sid,)).fetchone()
    s = c.execute("SELECT * FROM signals WHERE id=?", (sid,)).fetchone()
    rep = pkg / "evidence" / "REPORT.md" if (pkg / "evidence" / "REPORT.md").exists() else pkg / "REPORT.md"
    if not r or not s or not rep.exists(): skipped += 1; print("skip", pkg.name, "no review/signal row or no REPORT.md"); continue
    f = json.loads(r[2])
    if "rho_max_ratio" not in f:          # fit stored before decision 0059: its decision used the old rule; it needs a re-review
        stale.append(pkg.name); continue
    reasons = [x for x in (r[1] or "").split("; ") if x]
    md = render_report(r[0], sid, f, reasons, dict(zip(cols, s)))
    if md != rep.read_text(encoding="utf-8"):
        changed += 1
        if not dry:
            rep.with_name(f"REPORT.md.before-{commit}").write_text(rep.read_text(encoding="utf-8"), encoding="utf-8"); rep.write_text(md, encoding="utf-8")
print(f"packages {n}; re-rendered {changed}{' (dry run)' if dry else ''}; skipped {skipped}; "
      f"fit stored before decision 0059 (needs tools/rereview.py, not a re-render): {len(stale)}")
