"""Decision 0088: flag accuracy on planets injected into confirmed-planet HOST light curves, real planets masked.
0086 showed injections on quiet hosts cannot fail even the known-bad v1 flags. Planet hosts carry the activity, contamination
and red noise that make real planets trip flags. Hosts: development-part CP/KP hosts of population_0083 (the holdout is not
touched); every catalogued TOI of the host is masked at its real times (truth.mask_known_raw, 1.5 durations) before injection.
Original 0086 notes follow.

Confirmed planets are too few to show that a flag with a true false-rejection rate of 1-2% passes the 2% limit (A4); the field
measures light-curve flags on injected transits (Thompson et al. 2018 §3-4; Kunimoto et al. 2025 §5). For each host of the
pre-registered A5 sample (1,000 searched stars with no candidate, TOI, known planet or EB), K planets are injected (truth.inject,
streams flaginj1..K, batman, limb darkened), the light curve is prepared as production, and vet() plus the LEO tests run at the
injected ephemeris, with the 0081 statistics off and on. Records are evaluated later by arithmetic (tools/loop_engine.py
--inject). Resumable. Never on the live root.
  VIC_ROOT=<trial root> python tools/flag_inject_hosts.py run OUT.jsonl SHARD NSHARDS [K]"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys, os, json, time, sqlite3

CAL = _p.Path(__file__).resolve().parents[1] / "ops" / "calibration"


def run(out, shard, nsh, K=3):
    from concurrent.futures import ThreadPoolExecutor
    import numpy as np
    from vic.config import ROOT, SWITCHES
    from vic.fetch import plan, download_star
    from vic.analyze import prepare, stellar
    from vic.vet import vet
    from vic import campaign, leo, truth
    assert "/var/lib/vic" not in str(ROOT)
    pop = json.load(open(CAL / "population_0083.preregistered.json"))["sample"]
    hosts = sorted({x["tic"] for x in pop if x["label"] == "planet" and x["part"] == "dev"})
    toi = {}
    import csv
    for row_ in csv.DictReader(open(_p.Path(os.environ.get("TOI_CSV", "/var/lib/vic/state/toi.csv")))):
        try: toi.setdefault(int(row_["TIC ID"]), []).append(dict(period=row_["Period (days)"], epoch=row_["Epoch (BJD)"], dur_h=row_["Duration (hours)"]))
        except (ValueError, KeyError): pass
    hosts = [t for t in hosts if t % int(nsh) == int(shard)]
    outp = _p.Path(out); done = {json.loads(l)["key"] for l in open(outp)} if outp.exists() else set()
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    clean = lambda d: {k: (None if isinstance(v, float) and not np.isfinite(v) else v) for k, v in d.items()}
    with ThreadPoolExecutor(8) as pool:
        for tic in hosts:
            keys = [f"{tic}:flaginj{k}" for k in range(1, int(K) + 1)]
            if all(k in done for k in keys): continue
            t_ = time.time()
            try:
                r = live.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (tic,)).fetchone()
                if r is None: raise RuntimeError("not in targets")
                row = dict(zip(campaign.COLS, r))
                lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
                if lc is None: raise RuntimeError("no 2-minute data")
                rad, rho, teff = stellar(lc["meta"], row)
                lc = truth.mask_known_raw(lc, toi.get(tic, []))          # the host's real planets (and other TOIs) removed
            except Exception as e:
                with open(outp, "a") as f:
                    for k in keys: f.write(json.dumps(dict(key=k, tic=tic, error=repr(e)[:200])) + "\n")
                continue
            for key in keys:
                if key in done: continue
                rec = dict(key=key, tic=tic, label="inject_host", n_masked=len(toi.get(tic, [])), rad=rad, rho=rho, teff=teff, tmag=row.get("tmag"))
                try:
                    lcx, par = truth.inject(lc, float(rad or 1.0), float(teff or 5700.0), tic, tag="host" + key.split(":")[1])
                    rec["inj"] = par
                    P, t0, D = par["period"], par["t0"] - 2457000.0, par["dur_h"] / 24
                    if par["n_in_data"] < 1 or D <= 0: raise RuntimeError("no transit in data")
                    d = prepare(lcx, row); dd = d.get("native") or d
                    for k, on in (("v1", False), ("rn", True)):
                        SWITCHES["flags_red_noise"] = on; rec[k] = clean(vet(dd, P, t0, D, rho, rad, []))
                    SWITCHES["flags_red_noise"] = False
                    m_, _, _, why = leo.compute(tic, 1, dd["t"], dd["r"], dd["sig"], P, t0, D, leo.star_dict(rad or 1.0, teff or 5700.0))
                    rec["leo_why"] = why
                except Exception as e: rec["error"] = repr(e)[:200]
                rec["sec"] = round(time.time() - t_, 1); t_ = time.time()
                with open(outp, "a") as f: f.write(json.dumps(rec, default=str) + "\n")


if __name__ == "__main__":
    run(*sys.argv[2:6])
