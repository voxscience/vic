"""Target rows for pre-registered stars missing from Vic's target table, built as Vic builds its own: 2-minute sectors from MAST
(SPOC light curves, 120 s), stellar values from the TIC; known_toi = 0 for every calibration star (blind)."""
import os, json, sqlite3, time
from astroquery.mast import Observations
R = os.environ["VIC_ROOT"]; assert R == "~/calib-root"
sample = {x["tic"]: x for x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample.preregistered.json")))["sample"]}
c = sqlite3.connect(f"{R}/state/vic.db")
have = {t for (t,) in c.execute("SELECT tic FROM targets WHERE tic IN (%s)" % ",".join(map(str, sample)))}
import tess_stars2px as tp
for tic in sorted(set(sample) - have):
    x = sample[tic]
    for i in range(4):
        try:
            o = Observations.query_criteria(obs_collection="TESS", target_name=str(tic), dataproduct_type="timeseries", t_exptime=[119, 121])
            break
        except Exception as e: time.sleep(20 * (i + 1)); o = None
    secs = sorted({int(s) for s in o["sequence_number"]}) if o is not None and len(o) else []
    res = tp.tess_stars2px_function_entry([tic], [x["ra"]], [x["dec"]]); alls = sorted({int(s) for s in res[3] if s > 0})
    c.execute("INSERT OR REPLACE INTO targets(tic, priority, nsec, tmag, teff, rad, known_toi, status, tries, updated, ra, dec, sectors, nsec_total) "
              "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (tic, 0.0, len(secs), x["tmag"], x["teff"], x["rad"], 0, "TODO", 0, time.time(), x["ra"], x["dec"],
              ",".join(map(str, secs)), len(alls)))
    print(tic, "2-min sectors", secs, "all", len(alls), flush=True)
c.execute("UPDATE targets SET known_toi=0, status='TODO' WHERE tic IN (%s)" % ",".join(map(str, sample))); c.commit()
print("targets now", c.execute("SELECT count(*) FROM targets WHERE tic IN (%s)" % ",".join(map(str, sample))).fetchone()[0])
