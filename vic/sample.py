"""The searchable-dwarf sample (decision 0014): rates on a clean, defined set of stars beside the rates on all stars.

Member: Gaia G < 14, parallax/error > 5, logg > 3.5, TIC contamination ratio < 0.5, RUWE <= 1.4. A star with any of these
unknown is not a member. Subsamples: M dwarfs (Teff < 3900 K) and stars with at least 5 sectors.
Values: TIC 8 (MAST) and RUWE from Gaia DR3, by the TIC's Gaia source id. python -m vic.sample fills star_props for
searched stars; it resumes where it stopped."""
import io, sys, time
import pandas as pd
from .db import connect, now
from .ops.store import Heart, NetworkError

MEMBER = "p.gmag < 14 AND p.plx_snr > 5 AND p.logg > 3.5 AND p.contratio < 0.5 AND p.ruwe <= 1.4"
SAMPLES = (("all stars", None), ("searchable dwarfs", MEMBER), ("searchable M dwarfs", MEMBER + " AND p.teff < 3900"),
           ("searchable, 5+ sectors", MEMBER + " AND coalesce(t.nsec_total, t.nsec) >= 5"))
TIC_OK = "gmag < 14 AND plx_snr > 5 AND logg > 3.5 AND contratio < 0.5"

def members(c, where):
    """Searched stars of one sample."""
    return {r[0] for r in c.execute("SELECT r.tic FROM results r" + (f" JOIN star_props p ON p.tic=r.tic JOIN targets t ON t.tic=r.tic WHERE {where}" if where else ""))}

def coverage(c):
    n, k = c.execute("SELECT (SELECT COUNT(*) FROM results), (SELECT COUNT(*) FROM results r JOIN star_props p ON p.tic=r.tic WHERE p.ruwe IS NOT NULL OR NOT coalesce(" + TIC_OK + ", 0))").fetchone()
    return k / n if n else 0.0

def _tic(ids):
    from astroquery.mast import Catalogs
    for i in range(4):
        try: return Catalogs.query_criteria(catalog="Tic", ID=ids)["ID", "GAIA", "GAIAmag", "plx", "e_plx", "logg", "contratio", "Teff"].to_pandas()
        except Exception as e: why = type(e).__name__; time.sleep(10 * (i + 1))
    raise NetworkError(f"TIC query failed ({why})")

def _ruwe_dr2(ids):
    """RUWE for TIC Gaia IDs that are Gaia DR2 source IDs with no DR3 source of the same ID (about 4% of stars): the DR3 match from
    Gaia's own gaiadr3.dr2_neighbourhood table, kept only when unambiguous (one DR3 source within 1 arcsec and 0.1 mag)."""
    import requests
    q = ("SELECT n.dr2_source_id AS source_id, g.ruwe, n.angular_distance, n.magnitude_difference FROM gaiadr3.dr2_neighbourhood n "
         f"JOIN gaiadr3.gaia_source g ON g.source_id = n.dr3_source_id WHERE n.dr2_source_id IN ({','.join(map(str, ids))})")
    for i in range(2):
        try:
            r = requests.post("https://gea.esac.esa.int/tap-server/tap/sync", timeout=300, data=dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", QUERY=q))
            if r.status_code == 200:
                d = pd.read_csv(io.StringIO(r.text), dtype={"source_id": "int64"})
                d = d[(d.angular_distance < 1000) & (d.magnitude_difference.abs() < 0.1)]   # angular_distance is in mas
                one = d.groupby("source_id").filter(lambda g: len(g) == 1)
                return one[["source_id", "ruwe"]]
        except Exception: pass
        time.sleep(10 * (i + 1))
    return pd.DataFrame(columns=["source_id", "ruwe"])          # the DR3 IDs still stand; the rest are retried later

def _ruwe(ids):
    import requests
    q = f"SELECT source_id, ruwe FROM gaiadr3.gaia_source WHERE source_id IN ({','.join(map(str, ids))})"
    for i in range(4):
        try:
            r = requests.post("https://gea.esac.esa.int/tap-server/tap/sync", timeout=300, data=dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", QUERY=q))
            if r.status_code == 200:
                d = pd.read_csv(io.StringIO(r.text), dtype={"source_id": "int64"})
                miss = sorted(set(ids) - set(d.source_id))
                return pd.concat([d, _ruwe_dr2(miss)], ignore_index=True) if miss else d
            why = f"HTTP {r.status_code}"
        except Exception as e: why = type(e).__name__
        time.sleep(10 * (i + 1))
    raise NetworkError(f"Gaia query failed ({why})")

def fill(limit=None, chunk=1000):
    from concurrent.futures import ThreadPoolExecutor
    c = connect(); h = Heart(c); num = lambda v: None if pd.isna(v) else float(v)
    with ThreadPoolExecutor(3) as ex:
        todo = [r[0] for r in c.execute("SELECT tic FROM results WHERE tic NOT IN (SELECT tic FROM star_props) ORDER BY tic" + (f" LIMIT {int(limit)}" if limit else ""))]
        parts = [todo[i:i + chunk] for i in range(0, len(todo), chunk)]
        for n, (ids, d) in enumerate(zip(parts, ex.map(_tic, parts)), 1):
            got = {int(r.ID): r for r in d.itertuples()}; rows = []
            for t in ids:
                r = got.get(t); g = None if r is None or pd.isna(r.GAIA) or not str(r.GAIA).strip().isdigit() else int(r.GAIA)
                rows.append((t, g) + ((None,) * 5 if r is None else (num(r.GAIAmag), num(r.plx / r.e_plx) if r.e_plx and r.e_plx > 0 else None, num(r.logg), num(r.contratio), num(r.Teff))) + (now(),))
            c.executemany("INSERT OR REPLACE INTO star_props(tic, gaia, gmag, plx_snr, logg, contratio, teff, utc) VALUES(?,?,?,?,?,?,?,?)", rows)
            h.beat(f"TIC values {n}/{len(parts)}"); print(f"TIC {n}/{len(parts)}", flush=True)
        todo = c.execute(f"SELECT gaia FROM star_props WHERE ruwe IS NULL AND gaia IS NOT NULL AND ruwe_utc IS NULL AND {TIC_OK} ORDER BY gaia").fetchall()
        parts = [[r[0] for r in todo[i:i + 2 * chunk]] for i in range(0, len(todo), 2 * chunk)]
        for n, (ids, d) in enumerate(zip(parts, ex.map(_ruwe, parts)), 1):
            v = dict(zip(d.source_id, d.ruwe)); u = now()
            c.executemany("UPDATE star_props SET ruwe=?, ruwe_utc=? WHERE gaia=?", [(num(v[g]) if g in v else None, u, g) for g in ids])
            h.beat(f"Gaia values {n}/{len(parts)}"); print(f"Gaia {n}/{len(parts)}", flush=True)

if __name__ == "__main__":
    fill(int(sys.argv[1]) if len(sys.argv) > 1 else None)
