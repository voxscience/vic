"""Per-sector filename constants and per-star sector lists, so light-curve URLs can be built
directly with no MAST search queries (the search service is the slow, flaky part)."""
import io, json, time, requests, pandas as pd
from .config import STATE
from .db import connect

UA = {"User-Agent": "vic-pipeline/1.0 (+https://github.com/voxscience/vic)"}

def get(url, missing=(404,), tries=4, **kw):
    """GET that tells 'not published yet' (None) from an outage (NetworkError), so a bad hour at the archive can never
    shorten the sector list."""
    from .ops.store import NetworkError
    why = ""
    for i in range(tries):
        try:
            r = requests.get(url, headers={**UA, **kw}, timeout=120)
            if r.status_code in (200, 206): return r
            if r.status_code in missing: return None
            why = f"HTTP {r.status_code}"
        except requests.RequestException as e: why = type(e).__name__
        time.sleep(10 * (i + 1))
    raise NetworkError(f"{why}: {url}")

def sector_constants(max_sector=140):
    out, misses = {}, 0
    for s in range(1, max_sector + 1):
        r = get(f"https://archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_{s}_lc.sh", Range="bytes=0-600")
        lines = [l for l in r.text.splitlines() if l.startswith("curl")] if r is not None else []
        if not lines:
            misses += 1
            if misses >= 3: break
            continue
        misses = 0
        fn = lines[0].split(" -o ")[1].split()[0]          # tess2018206045859-s0001-0000000278660115-0120-s_lc.fits
        parts = fn.split("-")
        out[s] = dict(ts=parts[0][4:], scid=parts[3])
    (STATE / "sectors.json").write_text(json.dumps(out))
    return out

def update():
    consts = sector_constants()
    rows = []
    for s in consts:
        r = get(f"https://tess.mit.edu/public/target_lists/2m/all_targets_S{s:03d}_v1.csv")
        if r is None: continue
        df = pd.read_csv(io.StringIO(r.text), comment="#"); df.columns = [c.strip() for c in df.columns]
        df["sector"] = s; rows.append(df[["TICID", "RA", "Dec", "sector"]])
    a = pd.concat(rows)
    g = a.groupby("TICID").agg(ra=("RA", "median"), dec=("Dec", "median"),
                               sectors=("sector", lambda x: ",".join(map(str, sorted(set(x)))))).reset_index()
    c = connect()
    for col, typ in (("ra", "REAL"), ("dec", "REAL"), ("sectors", "TEXT")):
        try: c.execute(f"ALTER TABLE targets ADD COLUMN {col} {typ}")
        except Exception: pass
    c.execute("BEGIN")
    # Stars already searched get re-queued when TESS has observed them again since.
    c.executemany("UPDATE targets SET status='QUEUED' WHERE tic=? AND status='DONE' AND sectors IS NOT NULL AND sectors<>?",
                  [(int(r.TICID), r.sectors) for r in g.itertuples()])
    c.executemany("UPDATE targets SET ra=?, dec=?, sectors=? WHERE tic=?",
                  [(float(r.ra), float(r.dec), r.sectors, int(r.TICID)) for r in g.itertuples()])
    c.execute("COMMIT")
    print("sectors updated for", len(g), "stars; sector constants", len(consts), flush=True)

if __name__ == "__main__":
    update()
