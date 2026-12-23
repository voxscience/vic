"""Calibration root (decision 0058): copy of the gate trial root with no signals, reviews or packages; the 120 pre-registered
stars as targets; their catalogue entries removed from known.csv and toi.csv. Run once with VIC_ROOT=~/calib-root."""
import os, json, sqlite3, shutil, pathlib, pandas as pd
R = pathlib.Path(os.environ["VIC_ROOT"]); assert str(R) == "~/calib-root"
S = R / "state"; sample = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample.preregistered.json")))["sample"]
tics = sorted({x["tic"] for x in sample})
for d in ("evidence", "fap", "secondary", "deep_stage1", "triceratops", "imaging", "exofop_dl", "predictions"):
    shutil.rmtree(S / d, ignore_errors=True)
for d in ("outbox", "candidates"): shutil.rmtree(R / d, ignore_errors=True)
for p in S.glob("gate_review_*.jsonl"): p.unlink()
for p in S.glob("live_copy.db*"): p.unlink()
(S / "zenodo_token.txt").unlink(missing_ok=True)
c = sqlite3.connect(S / "vic.db"); live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
for t in ("signals", "reviews", "results", "tces", "leo_metrics", "ffi_diff", "scores", "star_errors", "quarantine", "jobs"):
    try: c.execute(f"DELETE FROM {t}")
    except sqlite3.OperationalError: pass
for table in ("targets", "star_props"):
    cols = [r[1] for r in c.execute(f"PRAGMA table_info({table})")]; lcols = {r[1] for r in live.execute(f"PRAGMA table_info({table})")}
    use = [x for x in cols if x in lcols]
    rows = live.execute(f"SELECT {','.join(use)} FROM {table} WHERE tic IN ({','.join('?' * len(tics))})", tics).fetchall()
    c.executemany(f"INSERT OR REPLACE INTO {table}({','.join(use)}) VALUES({','.join('?' * len(use))})", rows)
    print(table, len(rows), "rows for", len(tics), "stars")
c.execute(f"UPDATE targets SET status='TODO' WHERE tic IN ({','.join('?' * len(tics))})", tics); c.commit()
k = pd.read_csv(S / "known.csv"); n0 = len(k); k = k[~k.tic.isin(tics)]; k.to_csv(S / "known.csv", index=False)
t = pd.read_csv(S / "toi.csv"); m0 = len(t); t = t[~t["TIC ID"].isin(tics)]; t.to_csv(S / "toi.csv", index=False)
print("known.csv", n0, "->", len(k), "; toi.csv", m0, "->", len(t))
missing = [x for x in tics if not c.execute("SELECT 1 FROM targets WHERE tic=?", (x,)).fetchone()]
print("stars not in the target list:", missing)
