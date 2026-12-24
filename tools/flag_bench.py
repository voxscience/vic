"""Decision 0066 / trust test A4: how often each vetting flag fires on TFOP-confirmed planets (false flags; A4 limit 2%) and on
TFOP false positives (catch rate). vet() runs at the catalogue ephemeris on the prepared light curve exactly as the search
calls it, with no known objects (blind). Resumable; MAST failures are recorded, not fatal. Never on the live root.
  VIC_ROOT=<trial root> python tools/flag_bench.py run SAMPLE.json OUT.jsonl
  python tools/flag_bench.py report OUT.jsonl REPORT.md"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys, os, json, time, sqlite3, collections


def retry(f, what):
    for i in range(4):
        try: return f()
        except Exception as e: print("MAST error", what, repr(e)[:100], flush=True); time.sleep(20 * (i + 1))
    return None


def wilson(k, n, z=1.96):
    if n == 0: return float("nan"), float("nan")
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return max(0.0, c - h), min(1.0, c + h)


def run(sample_file, out):
    from concurrent.futures import ThreadPoolExecutor
    from vic.config import ROOT
    from vic.fetch import plan, download_star
    from vic.analyze import prepare, stellar
    from vic.vet import vet
    from vic import campaign
    assert "/var/lib/vic" not in str(ROOT)
    S = json.load(open(sample_file))["sample"]; outp = _p.Path(out)
    done = {json.loads(l)["tic"] for l in open(outp)} if outp.exists() else set()
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    todo = [x for x in S if x["tic"] not in done]
    need = [x["tic"] for x in todo if not live.execute("SELECT 1 FROM targets WHERE tic=?", (x["tic"],)).fetchone()]
    tic = {}
    if need:
        from astroquery.mast import Catalogs, Observations
        for i in range(0, len(need), 50):
            r = retry(lambda: Catalogs.query_criteria(catalog="Tic", ID=[str(v) for v in need[i:i + 50]]), "TIC batch")
            for row in (r if r is not None else []): tic[int(row["ID"])] = row
    fl = lambda v: None if v is None or str(v) in ("--", "nan") else float(v)
    with ThreadPoolExecutor(12) as pool:
        for x in todo:
            rec = dict(tic=x["tic"], toi=x["toi"], label=x["label"], disposition=x["disposition"], period=x["period"])
            try:
                r = live.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (x["tic"],)).fetchone()
                if r: row = dict(zip(campaign.COLS, r))
                else:
                    m = tic.get(x["tic"])
                    if m is None: raise RuntimeError("no TIC row")
                    o = retry(lambda: Observations.query_criteria(obs_collection="TESS", target_name=str(x["tic"]), dataproduct_type="timeseries",
                                                                  t_exptime=[119, 121]), x["tic"])
                    if o is None: raise RuntimeError("MAST observations failed")
                    secs = sorted({int(s) for s in o["sequence_number"]}) if len(o) else []
                    row = dict(zip(campaign.COLS, [None] * len(campaign.COLS)))
                    row.update(tic=x["tic"], priority=0.0, nsec=len(secs), tmag=fl(m["Tmag"]), teff=fl(m["Teff"]), rad=fl(m["rad"]), known_toi=0,
                               ra=float(m["ra"]), dec=float(m["dec"]), sectors=",".join(map(str, secs)))
                if not row.get("sectors"): raise RuntimeError("no 2-minute data")
                lc = download_star(x["tic"], plan(x["tic"], row["ra"], row["dec"], row["sectors"]), pool)
                if lc is None: raise RuntimeError("no light curve")
                d = prepare(lc, row); rad, rho, teff = stellar(lc["meta"], row)
                v = vet(d.get("native") or d, x["period"], x["epoch_bjd"] - 2457000.0, x["dur_h"] / 24, rho, rad, [])
                rec.update(flags=v["flags"], **{k: (float(v[k]) if isinstance(v[k], (int, float)) and v[k] is not None else v[k])
                                                for k in v if k not in ("flags", "known")})
                if os.environ.get("FLAG_LEO"):             # decision 0067: LEO-Vetter tests on the same light curve and ephemeris
                    from vic import leo
                    dd = d.get("native") or d
                    m, _, _, why = leo.compute(x["tic"], 1, dd["t"], dd["r"], dd["sig"], x["period"], x["epoch_bjd"] - 2457000.0, x["dur_h"] / 24,
                                               leo.star_dict(rad or 1.0, teff or 5700.0))
                    rec["leo"] = why
                    rec["leo_m"] = {k: m.get(k) for k in ("sig_dep", "trap_sig_dep", "transit_sig_dep", "sig_pri", "sig_sec", "sig_ter", "sig_pos", "Fred", "FA1", "FA2", "albedo", "sine_sig", "dep_sec", "dep") if k in m}
            except Exception as e: rec["error"] = repr(e)[:200]
            with open(outp, "a") as f: f.write(json.dumps(rec, default=str) + "\n")
            print(rec["toi"], rec["label"], rec.get("flags", rec.get("error")), flush=True)


def paired(sample_file, out, switch="harmonic_prewhiten"):
    """0064 step 2b: vet each false positive at its catalogue ephemeris with `switch` off and on, same light curve (paired)."""
    from concurrent.futures import ThreadPoolExecutor
    from math import comb
    from vic.config import ROOT, SWITCHES
    from vic.fetch import plan, download_star
    from vic.analyze import prepare, stellar
    from vic.vet import vet
    from vic import campaign
    assert "/var/lib/vic" not in str(ROOT)
    base = {json.loads(l)["tic"]: json.loads(l) for l in open(out.replace("_paired", ""))}   # rows (targets) from the main run
    S = [x for x in json.load(open(sample_file))["sample"] if x["label"] == "false_positive" and "error" not in base.get(x["tic"], {"error": 1})]
    outp = _p.Path(out); done = {json.loads(l)["tic"] for l in open(outp)} if outp.exists() else set()
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    from astroquery.mast import Catalogs, Observations
    with ThreadPoolExecutor(12) as pool:
        for x in S:
            if x["tic"] in done: continue
            rec = dict(tic=x["tic"], toi=x["toi"])
            try:
                m = Catalogs.query_criteria(catalog="Tic", ID=str(x["tic"]))[0]
                o = Observations.query_criteria(obs_collection="TESS", target_name=str(x["tic"]), dataproduct_type="timeseries", t_exptime=[119, 121])
                fl = lambda v: None if v is None or str(v) in ("--", "nan") else float(v)
                row = dict(zip(campaign.COLS, [None] * len(campaign.COLS)))
                row.update(tic=x["tic"], priority=0.0, tmag=fl(m["Tmag"]), teff=fl(m["Teff"]), rad=fl(m["rad"]), known_toi=0, ra=float(m["ra"]),
                           dec=float(m["dec"]), sectors=",".join(map(str, sorted({int(s) for s in o["sequence_number"]}))))
                lc = download_star(x["tic"], plan(x["tic"], row["ra"], row["dec"], row["sectors"]), pool)
                rad, rho, teff = stellar(lc["meta"], row)
                for k, on in (("off", False), ("on", True)):
                    SWITCHES[switch] = on; d = prepare(lc, row)
                    rec[k] = vet(d.get("native") or d, x["period"], x["epoch_bjd"] - 2457000.0, x["dur_h"] / 24, rho, rad, [])["flags"]
            except Exception as e: rec["error"] = repr(e)[:200]
            with open(outp, "a") as f: f.write(json.dumps(rec) + "\n")
            print(rec, flush=True)
    R = [json.loads(l) for l in open(outp)]; R = [r for r in R if "error" not in r]
    b = sum(bool(r["off"]) and not r["on"] for r in R); c = sum(bool(r["on"]) and not r["off"] for r in R)
    p = sum(comb(b + c, k) for k in range(b, b + c + 1)) / 2 ** (b + c) if b + c else 1.0
    print(f"n={len(R)}; flagged off {sum(bool(r['off']) for r in R)}, on {sum(bool(r['on']) for r in R)}; lost flag {b}, gained {c}; "
          f"McNemar one-sided p={p:.4f} -> {'FAIL (binary evidence erased)' if p < 0.05 else 'pass'}")
    for f in sorted({f for r in R for f in r["off"] + r["on"]}):
        lo = sum(f in r["off"] and f not in r["on"] for r in R); ga = sum(f in r["on"] and f not in r["off"] for r in R)
        print(f"  {f}: off {sum(f in r['off'] for r in R)}, on {sum(f in r['on'] for r in R)} (lost {lo}, gained {ga})")


def paired_all(sample_file, out, switch):
    """Decision 0070 development: every object of a sample (planets and false positives), vetted at its catalogue ephemeris with
    `switch` off and on on the same light curve; Vic flags and LEO-Vetter tests both ways. Planets: false flags (A4); false
    positives: catch rate. Paired, so McNemar tests apply."""
    from concurrent.futures import ThreadPoolExecutor
    from vic.config import ROOT, SWITCHES
    from vic.fetch import plan, download_star
    from vic.analyze import prepare, stellar
    from vic.vet import vet
    from vic import campaign, leo
    assert "/var/lib/vic" not in str(ROOT)
    S = json.load(open(sample_file))["sample"]
    outp = _p.Path(out); done = {json.loads(l)["tic"] for l in open(outp)} if outp.exists() else set()
    live = sqlite3.connect("file:/var/lib/vic/state/vic.db?mode=ro", uri=True)
    fl = lambda v: None if v is None or str(v) in ("--", "nan") else float(v)
    with ThreadPoolExecutor(12) as pool:
        for x in S:
            if x["tic"] in done: continue
            rec = dict(tic=x["tic"], toi=x["toi"], label=x["label"], disposition=x["disposition"])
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
                lc = download_star(x["tic"], plan(x["tic"], row["ra"], row["dec"], row["sectors"]), pool)
                if lc is None: raise RuntimeError("no light curve")
                rad, rho, teff = stellar(lc["meta"], row)
                P, t0, D = x["period"], x["epoch_bjd"] - 2457000.0, x["dur_h"] / 24
                for b_ in filter(None, os.environ.get("FLAG_BASE", "").split(",")): SWITCHES[b_] = True     # on in both arms
                for k, on in (("off", False), ("on", True)):
                    SWITCHES[switch] = on; d = prepare(lc, row); dd = d.get("native") or d
                    rec[k] = vet(dd, P, t0, D, rho, rad, [])["flags"]
                    if os.environ.get("FLAG_LEO"):
                        m_, _, _, why = leo.compute(x["tic"], 1, dd["t"], dd["r"], dd["sig"], P, t0, D, leo.star_dict(rad or 1.0, teff or 5700.0))
                        rec["leo_" + k] = why; rec["fred_" + k] = m_.get("Fred")
                SWITCHES[switch] = False
            except Exception as e: rec["error"] = repr(e)[:200]
            with open(outp, "a") as f: f.write(json.dumps(rec, default=str) + "\n")


def report(out, md):
    R = [json.loads(l) for l in open(out)]; ok = [r for r in R if "error" not in r]
    by = {lab: [r for r in ok if r["label"] == lab] for lab in ("planet", "false_positive")}
    flags = collections.Counter(f for r in ok for f in r["flags"])
    L = ["# Flag accuracy (decision 0066, trust test A4)", "",
         f"Objects: {len(R)}; measured {len(ok)} (planets {len(by['planet'])}, false positives {len(by['false_positive'])}); "
         f"errors {len(R) - len(ok)}: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(r['error'][:40] for r in R if 'error' in r).most_common(5)), "",
         "| Flag | Planets flagged (A4: <= 2%) | 95% | False positives flagged (catch) | 95% | A4 |", "|---|---|---|---|---|---|"]
    np_, nf = len(by["planet"]), len(by["false_positive"])
    for f, _ in flags.most_common():
        kp = sum(f in r["flags"] for r in by["planet"]); kf = sum(f in r["flags"] for r in by["false_positive"])
        a, b = wilson(kp, np_); c, d = wilson(kf, nf)
        L.append(f"| {f} | {kp} of {np_} ({kp / np_:.1%}) | {a:.1%}-{b:.1%} | {kf} of {nf} ({kf / nf:.1%}) | {c:.1%}-{d:.1%} | "
                 f"{'FAIL' if kp / np_ > 0.02 else 'pass'} |")
    lp = [r for r in by["planet"] if "leo" in r]; lf = [r for r in by["false_positive"] if "leo" in r]
    if lp:                                                  # decision 0067: old flag vs LEO-Vetter replacement, same objects
        L += ["", f"## Decision 0067: Vic flag vs LEO-Vetter test (default thresholds), same light curves ({len(lp)} planets, {len(lf)} FPs)", "",
              "| Test | Planets flagged | 95% | FPs caught | 95% |", "|---|---|---|---|---|"]
        for old, new in (("odd/even", "FP:odd_even"), ("secondary", "FP:secondary"), ("variable-star", "FA:sinusoidal")):
            for name, hit in ((f"Vic {old}", lambda r, o=old: o in r["flags"]), (f"LEO {new}", lambda r, n=new: n in r["leo"])):
                kp = sum(map(hit, lp)); kf = sum(map(hit, lf)); a, b_ = wilson(kp, len(lp)); c, d_ = wilson(kf, len(lf))
                L.append(f"| {name} | {kp} of {len(lp)} ({kp / len(lp):.1%}) | {a:.1%}-{b_:.1%} | {kf} of {len(lf)} ({kf / max(len(lf), 1):.1%}) | {c:.1%}-{d_:.1%} |")
    anyp = sum(bool(r["flags"]) for r in by["planet"]); anyf = sum(bool(r["flags"]) for r in by["false_positive"])
    L += ["", f"Any flag: planets {anyp} of {np_} ({anyp / max(np_, 1):.1%}); false positives {anyf} of {nf} ({anyf / max(nf, 1):.1%}).",
          "Flags are computed at the TOI catalogue ephemeris (period, epoch, duration), so search luck does not enter."]
    open(md, "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    {"run": lambda: run(sys.argv[2], sys.argv[3]), "report": lambda: report(sys.argv[2], sys.argv[3]),
     "paired": lambda: paired(sys.argv[2], sys.argv[3]),
     "paired_all": lambda: paired_all(sys.argv[2], sys.argv[3], sys.argv[4])}[sys.argv[1]]()
