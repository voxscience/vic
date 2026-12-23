"""Record the deep checks done by hand on 2026-12-13 so the automatic pass doesn't redo them."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import json, sqlite3
c = sqlite3.connect(vpath("state/vic.db"))
try: c.execute("ALTER TABLE reviews ADD COLUMN deep TEXT")
except Exception: pass
manual = {
    160585062: ("STRONG", "manual 2026-12-13: package item B; FPP 0.021 (Gemini), 0.024 (Palomar K)"),
    270494650: ("STRONG", "manual 2026-12-13: package item C; FPP 0.0095; sector-47 diff-image offset hint 13.6+/-3.9\""),
    262843927: ("STRONG", "manual 2026-12-13: package item D (marginal); FPP 0.031, no imaging"),
    37117064: ("DEMOTED", "manual 2026-12-13: same object as TOI-4706.01; 22.3 d period evidently already known to TFOP"),
}
for tic, (st, note) in manual.items():
    n = c.execute("update reviews set status=?, deep=? where tic=? and status in ('SHORTLIST','UPDATE')",
                  (st, json.dumps(dict(utc="2026-12-13", reasons=[] if st == "STRONG" else [note], note=note)), tic)).rowcount
    print(tic, st, n)
c.commit()
print(c.execute("select tic, status, deep is null from reviews where status in ('SHORTLIST','UPDATE','STRONG','DEMOTED','CAUTION')").fetchall())
