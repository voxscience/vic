"""Keeps the star queue full of the stars most likely to give a new planet (decisions 0035, 0036).  python -m vic.feeder [lists | ctl | pool]

The supervisor starts this once a day, after every target refresh, and when less than `floors.queue_hours` of work is queued.
One ranking for every star: full-frame stars, 2-minute stars, and stars searched before, by vic/ranking.py.
  tier 1  searchable dwarfs: G < 14 or Tmag < 13.5, parallax/error > 5, log g > 3.6, contamination < 0.5
  tier 2  the rest; taken only when tier 1 is used up
A star searched before counts with what a new search adds: new sectors, or a change of the search rules (`feeder.rules_*`).
Each run gives every queued star its current rank and adds the best stars until `feeder.refill_hours` of the best work is queued.
Giants and hosts of retired TOIs are left out, as in targets.py. Bulk files only, never one query per star."""
import io, json, re, sys, time
import numpy as np, pandas as pd, requests
from .config import STATE
from .db import connect
from .ops import store
from .ops.platform import OPS
from .ops.probes import hunt_rate
from .sectors import UA, get

LISTS = "https://archive.stsci.edu/hlsps/tess-spoc/target_lists/"
CTL = "https://archive.stsci.edu/missions/tess/catalogs/tic_v82/"
DIR, PARAMS, POOL = STATE / "ffi_lists", STATE / "ffi_ctl.parquet", STATE / "ffi_pool.parquet"
KEEP = ["ID", "plx", "e_plx", "GAIAmag", "Tmag", "Teff", "logg", "rad", "mass", "contratio"]
log = lambda *a: print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)

def lists(heart):
    """Download the per-sector star lists that are new. Returns the number of new files."""
    DIR.mkdir(exist_ok=True); r = get(LISTS); new = 0
    for f in sorted(set(re.findall(r'href="(s0\d{3}\.csv)"', r.text))):
        if (DIR / f).exists(): continue
        b = get(LISTS + f)
        if b is None: continue
        if not b.content.startswith(b"#TIC_ID") or not b.content.endswith(b"\n"): log("incomplete list, next time:", f); continue
        t = DIR / (f + ".tmp"); t.write_bytes(b.content); t.replace(DIR / f); new += 1; heart.beat(f"star list {f}")
    return new

def read_lists(two=None):
    """Every star with its position, its number of sectors, and whether one of them has 30-minute data. two: (tic, ra, dec, sector)
    rows of 2-minute data; a sector that has both counts once."""
    a = pd.concat([pd.read_csv(f, header=0, names=["tic", "ra", "dec"]).assign(sector=int(f.stem[1:])) for f in sorted(DIR.glob("s0*.csv"))] + ([] if two is None else [two]))
    a["slow"] = (a.sector <= 26) & (np.arange(len(a)) < len(a) - (0 if two is None else len(two)))
    a = a.sort_values("slow", ascending=False, kind="stable").drop_duplicates(["tic", "sector"]); g = a.groupby("tic")
    return pd.DataFrame(dict(ra=g.ra.first(), dec=g.dec.first(), n=g.size(), slow=g.slow.any())).reset_index()

def two_minute(c):
    """2-minute sectors of the target table whose light curves are published."""
    have = set(map(int, json.loads((STATE / "sectors.json").read_text()))); t = pd.read_sql("SELECT tic, ra, dec, sectors FROM targets WHERE sectors<>'' AND ra IS NOT NULL", c)
    t = t.assign(sector=t.sectors.str.split(",")).explode("sector"); t["sector"] = t.sector.astype(int); return t.loc[t.sector.isin(have), ["tic", "ra", "dec", "sector"]]

def whole_lines(b, n, first):
    """The lines that start inside the first n bytes of b; b reaches past n so that the last of them is complete."""
    i = 0 if first else b.index(b"\n") + 1; j = b.find(b"\n", n)
    return b[i:j + 1] if j >= 0 else b[i:]

def ctl(heart, n=32 << 20, threads=5):
    """The 10 GB Candidate Target List, keeping the stars of the sector lists. The archive gives each connection about
    1 MB/s and refuses many at once: five connections, each block retried with growing pauses."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    ids = read_lists().tic.values
    names = re.findall(r"^\s*\[(\w+)\] \[", get(CTL + "tic_column_description.txt").text, re.M); u = CTL + "exo_CTL_08.01.csv"
    size = int(requests.head(u, headers=UA, timeout=60).headers["content-length"])
    def block(a):
        end = min(a + n + 16384, size); why = ""
        for i in range(8):
            try:
                r = requests.get(u, headers={**UA, "Range": f"bytes={a}-{end - 1}"}, timeout=(10, 120))
                if r.status_code == 206 and len(r.content) == end - a: break
                why = f"HTTP {r.status_code}, {len(r.content)} bytes"
            except requests.RequestException as e: why = type(e).__name__
            time.sleep(10 * (i + 1))
        else: raise store.NetworkError(f"{why}: star catalogue at byte {a}")
        # a line that starts exactly at a belongs to the block before, whose search for a line end begins at its byte n
        b = whole_lines(r.content, n, a == 0)
        d = pd.read_csv(io.BytesIO(b), header=None, names=names, usecols=KEEP, low_memory=False); return len(d), d[np.isin(d.ID.values, ids)]
    starts, out, rows = range(0, size, n), [], 0
    with ThreadPoolExecutor(threads) as ex:
        for i, f in enumerate(as_completed([ex.submit(block, a) for a in starts]), 1):
            k, d = f.result(); rows += k; out.append(d); heart.beat(f"star catalogue {i}/{len(starts)}")
            if i % 20 == 0: log(f"star catalogue {i}/{len(starts)}, {rows} rows, {sum(map(len, out))} kept")
    p = pd.concat(out).drop_duplicates("ID"); t = PARAMS.with_suffix(".tmp"); p.to_parquet(t); t.replace(PARAMS); log(f"catalogue: {rows} rows; parameters for {len(p)} of {len(ids)} stars")

def build_pool(g, p, toi, t=None):
    """One row per star that may be searched: tier, score, and what the search needs. t: target table, for stars the catalogue lacks. Pure function."""
    from .ranking import score
    g = g.merge(p.drop(columns=[x for x in ("ra", "dec") if x in p]), left_on="tic", right_on="ID", how="left")
    if t is not None:
        g = g.merge(t.rename(columns=dict(tmag="t_Tmag", teff="t_Teff", rad="t_rad")), on="tic", how="left")
        for k in ("Tmag", "Teff", "rad"): g[k] = g[k].fillna(g["t_" + k])
    bad = toi["TFOPWG Disposition"].isin(["FP", "FA"]); hosts = toi[~bad].groupby("TIC ID")["TOI"].apply(lambda s: ",".join(map(str, s))).to_dict()
    g = g[~((g.rad > 3) | (g.logg < 3.6)) & ~g.tic.isin(set(toi[bad]["TIC ID"]))].copy()
    good = ((g.GAIAmag < 14) | (g.Tmag < 13.5)) & (g.plx / g.e_plx > 5) & (g.logg > 3.5) & (g.contratio < 0.5)
    g["tier"] = np.where(good, 1, 2); g["known_toi"] = g.tic.map(hosts)
    g["score"] = score(g.n, g.Tmag, g.Teff, g.rad, g.mass, g.contratio, g.known_toi.notna())
    return g[["tic", "ra", "dec", "n", "slow", "Tmag", "Teff", "rad", "mass", "contratio", "known_toi", "tier", "score"]]

def refresh_pool(heart, c):
    """Rebuild the pool every run: 2-minute sectors, TOIs and star lists change. An archive outage never stops the feeder while an older pool exists."""
    try:
        n = lists(heart)
        if not PARAMS.exists(): ctl(heart)
        g = read_lists(two_minute(c)); heart.beat("star lists read")
        p = build_pool(g, pd.read_parquet(PARAMS), pd.read_csv(STATE / "toi.csv"), pd.read_sql("SELECT tic, tmag, teff, rad FROM targets", c))
        t = POOL.with_suffix(".tmp"); p.to_parquet(t); t.replace(POOL); log(f"pool: {len(p)} stars, {n} new sector lists", p.tier.value_counts().to_dict())
    except Exception as e:
        if not POOL.exists(): raise
        log("pool not refreshed, using the previous one:", repr(e)[:200])

def rank(pool, done, cfg, t=None):
    """The pool with `key`, the order of the queue: what searching the star now is worth, tier 1 always before tier 2. done: (tic, nsec, utc) of
    finished searches. New sectors count once the last search is 30 days old: files that stay missing must not bring a star back every day."""
    from .ranking import score, value
    p = pool.merge(done, on="tic", how="left"); s = p.nsec.notna().values; before = np.zeros(len(p)); w = p[s]
    before[s] = score(np.minimum(w.nsec, w.n), w.Tmag, w.Teff, w.rad, w["mass"], w.contratio, w.known_toi.notna())
    late = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime((t or time.time()) - 30 * 86400)); utc = p.utc.fillna("")
    full = np.where(s & (utc >= late).values, before, p.score); old = s & (utc < cfg["rules_since"]).values & (p.slow.values | (not cfg["rules_slow_only"]))
    p["worth"] = value(full, before, s, old, cfg["rules_gain"]); p["again"] = s; p["key"] = p.worth + np.where(p.tier == 1, 1.0, 0.0)
    return p.sort_values("key", ascending=False, kind="stable")

def feed(c, p, want):
    """Queue the best `want` stars of the ranking and give every queued star its current rank. Returns {what: number queued now}."""
    st = dict(c.execute("SELECT tic, status FROM targets")); key = dict(zip(p.tic.tolist(), p.key.tolist())); t = time.time(); nn = lambda x: None if pd.isna(x) else x
    best = p[(p.worth > 0) | ~p.again].head(max(int(want), 0)); state = best.tic.map(st); new, again = best[state.isna()], best[state == "DONE"]
    rows = [(int(r.tic), float(r.key), int(r.n), nn(r.Tmag), nn(r.Teff), nn(r.rad), nn(r.known_toi), t, float(r.ra), float(r.dec), int(r.n)) for r in new.itertuples()]
    c.execute("BEGIN IMMEDIATE")
    try:
        # sectors '' = no 2-minute data; the planner then asks for full-frame light curves in every sector that saw the star
        c.executemany("INSERT OR IGNORE INTO targets(tic,priority,nsec,tmag,teff,rad,known_toi,status,tries,updated,ra,dec,sectors,nsec_total) "
                      "VALUES(?,?,?,?,?,?,?,'QUEUED',0,?,?,?,'',?)", rows)
        c.executemany("UPDATE targets SET status='QUEUED', updated=? WHERE tic=? AND status='DONE'", [(t, int(x)) for x in again.tic])
        c.executemany("UPDATE targets SET priority=? WHERE tic=?", [(key.get(x, 0.0), x) for x, in c.execute("SELECT tic FROM targets WHERE status='QUEUED'").fetchall()])
        c.execute("COMMIT")
    except Exception: c.execute("ROLLBACK"); raise
    return dict(new=len(new), again=len(again))

def retry_nodata(c, days=30, limit=5000):
    """Stars whose files were missing get another try later: archives publish late."""
    return c.execute("UPDATE targets SET status='QUEUED', updated=? WHERE tic IN (SELECT tic FROM targets WHERE status='NODATA' AND sectors IS NOT NULL "
                     "AND updated < ? LIMIT ?)", (time.time(), time.time() - days * 86400, limit)).rowcount

def main():
    c = connect(); heart = store.Heart(c); heart.beat("starting", force=True); cfg = OPS["feeder"]
    refresh_pool(heart, c); q = lambda: c.execute("SELECT COUNT(*) FROM targets WHERE status='QUEUED'").fetchone()[0]
    again = retry_nodata(c); want = int(hunt_rate(c) * cfg["refill_hours"]); skip = {t for t, in c.execute("SELECT tic FROM targets WHERE status NOT IN ('QUEUED','DONE','CLAIMED')")}
    pool = pd.read_parquet(POOL); pool = pool[~pool.tic.isin(skip)]; p = rank(pool, pd.read_sql("SELECT tic, nsec, utc FROM results", c), cfg); heart.beat("stars ranked")
    n = feed(c, p, want); top = p.head(want); left = int(((p.worth > 0) | ~p.again).sum()) - q()
    store.put(c, "feeder", dict(t=time.time(), added=n, retried=again, pool_left=left, queued=q(), predicted_per_1000=round(1000 * float(top.worth.mean()), 3)))
    if q() < OPS["floors"]["queue_min"]: store.incident(c, "queue", "critical", "no stars left to search", "set feeder.rules_since after a change of the search rules, or add a new source")
    log("queued", json.dumps(n), "retried", again, "now queued", q(), "left in the pool", left, f"| predicted leads per 1,000 in the next {len(top)}: {1000 * top.worth.mean():.2f}, sectors per star {top.n.mean():.1f}")

if __name__ == "__main__":
    a = sys.argv[1:] or ["feed"]; h = store.Heart()
    {"feed": main, "lists": lambda: lists(h), "ctl": lambda: ctl(h), "pool": lambda: refresh_pool(h, connect())}[a[0]]()
