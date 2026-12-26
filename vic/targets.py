"""Build the ranked target queue.

Priority = expected number of detectable new transiting planets around the star:
  sum over planet sizes R_p of  occurrence(R_p, star) * P_transit * P_detect(SNR)
with SNR estimated from the star's radius, TESS magnitude and number of sectors observed.
Known planet hosts get a multiplicity boost (systems with one transiting planet are
far more likely than random stars to have another).
"""
import io, math, time, requests, numpy as np, pandas as pd
from .config import STATE
from .db import connect, now

UA = {"User-Agent": "vic-pipeline/1.0 (+https://github.com/voxscience/vic)"}

from .ops.store import Heart
from .sectors import get

_heart = Heart()      # progress for the supervisor; does nothing outside it

def target_lists(max_sector=140):
    rows, misses = [], 0
    for s in range(1, max_sector + 1):
        url = f"https://tess.mit.edu/public/target_lists/2m/all_targets_S{s:03d}_v1.csv"
        r = get(url)
        if r is None:
            misses += 1
            if misses >= 3: break
            continue
        misses = 0
        df = pd.read_csv(io.StringIO(r.text), comment="#")
        df.columns = [c.strip() for c in df.columns]
        df["sector"] = s
        rows.append(df[["TICID", "Tmag", "sector"]])
        print(f"sector {s}: {len(df)}", flush=True); _heart.beat(f"target list, sector {s}")
    a = pd.concat(rows)
    g = a.groupby("TICID").agg(nsec=("sector", "nunique"), tmag=("Tmag", "median")).reset_index()
    g.to_parquet(STATE / "twomin_targets.parquet")
    return g

def toi_list():
    r = requests.get("https://exofop.ipac.caltech.edu/tess/download_toi.php?sort=toi&output=csv", timeout=300, headers=UA)
    df = pd.read_csv(io.StringIO(r.text))
    keep = ["TIC ID", "TOI", "TFOPWG Disposition", "TESS Disposition", "Period (days)", "Epoch (BJD)",
            "Duration (hours)", "Depth (ppm)"]
    df = df[keep]
    df.to_csv(STATE / "toi.csv", index=False)
    return df

def tic_params(tics):
    from astroquery.mast import Catalogs
    out = []
    tics = list(map(int, tics))
    for i in range(0, len(tics), 1000):
        for attempt in range(4):
            try:
                t = Catalogs.query_criteria(catalog="Tic", ID=tics[i:i + 1000])
                out.append(t[["ID", "Teff", "rad", "mass", "logg", "contratio"]].to_pandas())
                break
            except Exception as e:
                print("TIC query retry", i, e, flush=True); time.sleep(10 * (attempt + 1))
        print(f"TIC params {min(i+1000, len(tics))}/{len(tics)}", flush=True); _heart.beat(f"star parameters {min(i + 1000, len(tics))} of {len(tics)}")
    p = pd.concat(out)
    p["ID"] = p["ID"].astype(np.int64)
    return p

def priority(rad, mass, tmag, nsec, teff, contratio, nsec_spoc=None):
    """Expected detectable planets (relative units). nsec: sectors Vic can use (2-min + FFI);
    nsec_spoc: 2-min sectors only, used to estimate what the official SPOC search already caught."""
    nsec_spoc = nsec if nsec_spoc is None else nsec_spoc
    rad = np.where(np.isfinite(rad) & (rad > 0.08), rad, 1.0)
    mass = np.where(np.isfinite(mass) & (mass > 0.07), mass, rad)
    teff = np.where(np.isfinite(teff), teff, 5500)
    contr = np.where(np.isfinite(contratio), np.clip(contratio, 0, 10), 0.0)
    sigma1h = np.maximum(40.0, 60.0 * 10 ** (0.2 * (tmag - 10.0))) * np.sqrt(1 + contr)  # ppm in 1 hour
    total = 0
    cool = teff < 4000
    # (R_p in Earth radii, occurrence per star within P<~50 d for FGK, M-dwarf multiplier)
    for rp, occ, mboost in [(1.0, 0.25, 2.5), (1.5, 0.30, 2.0), (2.2, 0.30, 1.5), (3.5, 0.15, 0.7), (10, 0.03, 0.3)]:
        for P in (3.0, 10.0, 30.0):
            a_au = (mass * (P / 365.25) ** 2) ** (1 / 3)
            ptr = np.clip(0.00465 * rad / a_au, 0, 1)
            dur_h = 13.0 * (P / 365.25) ** (1 / 3) * rad / mass ** (1 / 3)
            depth = 84.0 * rp ** 2 / rad ** 2 / (1 + contr)
            ntr = np.maximum(nsec * 27.0 / P * 0.85, 0)
            snr = depth / sigma1h * np.sqrt(ntr * dur_h)
            pdet = 1 / (1 + np.exp(-(snr - 7.3) / 1.0)) * (ntr >= 2)
            # Planets the official SPOC search very likely already caught (high SNR in 2-min data) are not new.
            snr_spoc = depth / sigma1h * np.sqrt(np.maximum(nsec_spoc * 27.0 / P * 0.85, 0) * dur_h)
            spoc = 1 / (1 + np.exp(-(snr_spoc - 11.0) / 1.5)) * (nsec_spoc * 27.0 / P * 0.85 >= 2)
            pdet = pdet * (1 - 0.9 * spoc)
            total = total + occ / 3 * np.where(cool, mboost, 1.0) * ptr * pdet
    return total

def build(refresh_lists=True):
    c = connect()
    g = target_lists() if refresh_lists or not (STATE / "twomin_targets.parquet").exists() \
        else pd.read_parquet(STATE / "twomin_targets.parquet")
    toi = toi_list()
    from .known import build as build_known
    build_known()
    bad = toi["TFOPWG Disposition"].isin(["FP", "FA"])
    hosts = toi[~bad].groupby("TIC ID")["TOI"].apply(lambda s: ",".join(map(str, s))).to_dict()
    fp_hosts = set(toi[bad]["TIC ID"])
    print("2-min stars", len(g), "TOI hosts", len(hosts), flush=True)
    # Enrich stars observed in >=2 sectors (plus every TOI host) with TIC stellar parameters.
    want = g[(g.nsec >= 2) | g.TICID.isin(hosts)].TICID.values
    p = tic_params(want).drop_duplicates("ID")
    g = g.merge(p, left_on="TICID", right_on="ID", how="left")
    giant = (g.rad > 3) | (g.logg < 3.6)
    g = g[~giant & ~g.TICID.isin(fp_hosts)].copy()
    g["pri"] = priority(g.rad.values, g.mass.values, g.tmag.values, g.nsec.values, g.Teff.values, g.contratio.values)
    g.loc[g.TICID.isin(hosts), "pri"] *= 2.5  # multiplicity boost for known planet hosts
    g.loc[g.rad > 1.6, "pri"] *= 0.3  # subgiants: noisier, lower small-planet yield, already well searched
    g["pri"] = g.pri.fillna(0)
    t = now()
    rows = [(int(r.TICID), float(r.pri), int(r.nsec), float(r.tmag),
             None if pd.isna(r.Teff) else float(r.Teff), None if pd.isna(r.rad) else float(r.rad),
             hosts.get(r.TICID), time.time()) for r in g.itertuples()]
    g.to_parquet(STATE / "targets_full.parquet")
    c.execute("BEGIN")
    c.executemany("""INSERT INTO targets(tic,priority,nsec,tmag,teff,rad,known_toi,updated) VALUES(?,?,?,?,?,?,?,?)
                     ON CONFLICT(tic) DO UPDATE SET nsec=excluded.nsec,
                     tmag=excluded.tmag, teff=excluded.teff, rad=excluded.rad, known_toi=excluded.known_toi""", rows)
    c.execute("COMMIT")
    print(f"queue built: {len(rows)} stars at {t}", flush=True)
    from .sectors import update
    update()
    from .rank import rerank   # rank by total usable coverage (2-min + FFI)
    rerank()

if __name__ == "__main__":
    import sys
    build(refresh_lists="--cached" not in sys.argv)
