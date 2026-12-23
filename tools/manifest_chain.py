"""Tamper-evident daily record (council report, audit control 7).

Each run appends one entry to docs/manifests/chain.jsonl covering everything produced since the last entry:
new signals, reviews, injections, false alarms and runs (counts plus a SHA-256 of their rows in id order), the
outbox package hashes, and the code commit. Each entry includes the SHA-256 of the previous entry, so changing
or deleting any past entry breaks every later hash. Verify with:  tools\\manifest_chain.py --verify
Deposit chain.jsonl on Zenodo at each release to fix it in time publicly."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import ROOT as DATA
import sys, json, hashlib, pathlib, time, sqlite3
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vic.provenance import git_state

CHAIN = DATA / "state" / "manifests" / "chain.jsonl"   # outside git (daily appends); deposited on Zenodo at releases
TABLES = {"signals": "id", "reviews": "signal_id", "injections": "id", "falsealarms": "id", "runs": "run_id"}

def h(s):
    return hashlib.sha256(s.encode()).hexdigest()

def entries():
    return [json.loads(l) for l in open(CHAIN, encoding="utf-8")] if CHAIN.exists() else []

def verify():
    prev = "0" * 64
    for i, e in enumerate(entries()):
        body = {k: v for k, v in e.items() if k != "entry_sha256"}
        if e["prev_sha256"] != prev or h(json.dumps(body, sort_keys=True)) != e["entry_sha256"]:
            print(f"BROKEN at entry {i} ({e.get('utc')})"); return False
        prev = e["entry_sha256"]
    print(f"chain intact: {len(entries())} entries"); return True

def append():
    CHAIN.parent.mkdir(parents=True, exist_ok=True)
    ex = entries(); prev = ex[-1]["entry_sha256"] if ex else "0" * 64
    last = ex[-1]["high_water"] if ex else {}
    c = sqlite3.connect(DATA / "state" / "vic.db", timeout=60)
    tables, high = {}, {}
    for t, key in TABLES.items():
        lo = last.get(t)
        q = f"SELECT * FROM {t}" + (f" WHERE {key} > ?" if lo is not None else "") + f" ORDER BY {key}"
        rows = c.execute(q, (lo,) if lo is not None else ()).fetchall()
        tables[t] = dict(new_rows=len(rows), sha256=h(json.dumps(rows, default=str)))
        high[t] = rows[-1][[d[0] for d in c.execute(f"SELECT * FROM {t} LIMIT 0").description].index(key)] if rows else lo
    pk = {}
    for m in sorted((DATA / "outbox").glob("*/manifest.json")):
        mm = json.load(open(m)); pk[m.parent.name] = mm.get("zip_sha256")
    commit, dirty, branch = git_state()
    body = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), commit=commit, dirty=dirty, branch=branch,
                tables=tables, high_water=high, outbox=pk, prev_sha256=prev)
    body["entry_sha256"] = h(json.dumps(body, sort_keys=True))
    with open(CHAIN, "a", encoding="utf-8") as fh: fh.write(json.dumps(body, sort_keys=True) + "\n")
    print(json.dumps({k: body[k] for k in ("utc", "commit", "entry_sha256")}))

if __name__ == "__main__":
    sys.exit(0 if verify() else 1) if "--verify" in sys.argv else append()
