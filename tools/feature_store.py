"""Decision 0083 stage 1: measure once, evaluate many. For every object of the pre-registered population, vet() at the catalogue
ephemeris on the production-prepared light curve, with the 0081 red-noise statistics off and on, plus the LEO-Vetter tests; every
statistic vet() returns is stored, so rule variants are evaluated later by arithmetic (tools/loop_engine.py) without re-running.
Resumable; MAST failures recorded, not fatal. Never on the live root.
  VIC_ROOT=<trial root> python tools/feature_store.py run POP.json OUT.jsonl SHARD NSHARDS"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys, os, json, time, sqlite3


def retry(f, what):
    for i in range(4):
        try: return f()
        except Exception as e: print("MAST error", what, repr(e)[:100], flush=True); time.sleep(20 * (i + 1))
    return None


def run(pop, out, shard, nsh):
    from concurrent.futures import ThreadPoolExecutor
    import numpy as np
    from vic.config import ROOT, SWITCHES
    from vic.fetch import plan, download_star
    from vic.analyze import prepare, stellar
    from vic.vet import vet
    from vic import campaign, leo
    assert "/var/lib/vic" not in str(ROOT)
    S = [x for x in json.load(open(pop))["sample"] if x["tic"] % int(nsh) == int(shard)]      # one star in one shard
    outp = _p.Path(out); done = {json.loads(l)["toi"] for l in open(outp)} if outp.exists() else set()
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    fl = lambda v: None if v is None or str(v) in ("--", "nan") else float(v)
    clean = lambda d: {k: (None if isinstance(v, float) and not np.isfinite(v) else v) for k, v in d.items()}
    lcs = {}
    eph = {}
    if os.environ.get("FS_EPHEM"):
        # L38: measure at the ephemeris Vic itself found (population-search records), the quantity the flags use in operation
        import glob
        for f in glob.glob(os.environ["FS_EPHEM"] + "/state/rulebench/planet_*.jsonl"):
            for l in open(f):
                r = json.loads(l)
                if "error" in r: continue
                Pt = r["truth"]["period"]
                for sg in r["signals"]:
                    if Pt and any(abs(sg["period"] / (Pt * k) - 1) < 0.01 for k in (1, 0.5, 2)):
                        eph[r["toi"]] = (sg["period"], sg["t0"], sg["dur_h"]); break
        S = [x for x in S if x["toi"] in eph]
    with ThreadPoolExecutor(8) as pool:
        for x in S:
            if x["toi"] in done: continue
            rec = dict(tic=x["tic"], toi=x["toi"], label=x["label"], disposition=x["disposition"], part=x["part"], period=x["period"], dur_h=x["dur_h"])
            t_ = time.time()
            try:
                r = live.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (x["tic"],)).fetchone()
                if r: row = dict(zip(campaign.COLS, r))
                else:
                    from astroquery.mast import Catalogs, Observations
                    m = retry(lambda: Catalogs.query_criteria(catalog="Tic", ID=[str(x["tic"])]), x["tic"])
                    o = retry(lambda: Observations.query_criteria(obs_collection="TESS", target_name=str(x["tic"]), dataproduct_type="timeseries",
                                                                  t_exptime=[119, 121]), x["tic"])
                    if m is None or o is None or not len(m): raise RuntimeError("MAST failed")
                    m = m[0]; secs = sorted({int(v) for v in o["sequence_number"]}) if len(o) else []
                    row = dict(zip(campaign.COLS, [None] * len(campaign.COLS)))
                    row.update(tic=x["tic"], priority=0.0, nsec=len(secs), tmag=fl(m["Tmag"]), teff=fl(m["Teff"]), rad=fl(m["rad"]), known_toi=0,
                               ra=float(m["ra"]), dec=float(m["dec"]), sectors=",".join(map(str, secs)))
                if not row.get("sectors"): raise RuntimeError("no 2-minute data")
                if x["tic"] not in lcs:
                    lcs.clear(); lcs[x["tic"]] = download_star(x["tic"], plan(x["tic"], row["ra"], row["dec"], row["sectors"]), pool)
                lc = lcs[x["tic"]]
                if lc is None: raise RuntimeError("no light curve")
                rad, rho, teff = stellar(lc["meta"], row); rec.update(rad=rad, rho=rho, teff=teff, tmag=row.get("tmag"))
                P, t0, D = x["period"], x["epoch_bjd"] - 2457000.0, x["dur_h"] / 24
                if eph: P, t0, D = eph[x["toi"]][0], eph[x["toi"]][1] - 2457000.0, eph[x["toi"]][2] / 24; rec.update(ephem="vic", period=P, dur_h=D * 24)
                d = prepare(lc, row); dd = d.get("native") or d
                for k, on in (("v1", False), ("rn", True)):
                    SWITCHES["flags_red_noise"] = on; rec[k] = clean(vet(dd, P, t0, D, rho, rad, []))
                SWITCHES["flags_red_noise"] = False
                m_, _, _, why = leo.compute(x["tic"], 1, dd["t"], dd["r"], dd["sig"], P, t0, D, leo.star_dict(rad or 1.0, teff or 5700.0))
                rec["leo_why"] = why; rec["leo"] = {k: v for k, v in (m_ or {}).items() if isinstance(v, (int, float)) and not isinstance(v, bool) and np.isfinite(v)}
            except Exception as e: rec["error"] = repr(e)[:200]
            rec["sec"] = round(time.time() - t_, 1)
            with open(outp, "a") as f: f.write(json.dumps(rec, default=str) + "\n")


if __name__ == "__main__":
    run(*sys.argv[2:6])
