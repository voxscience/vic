"""Decision 0071 development measurement: the current CANDIDATE rule (red-noise SNR + SDE, 0013) vs the LEO-Vetter false-alarm
suite replacing SDE, evaluated offline on the same searches. Detrending: 0070 biweight on (fixed for this measurement).

  python tools/rule_bench.py run MODE SHARD NSHARDS     MODE = null | planet | inject; appends state/rulebench/MODE_SHARD.jsonl
  python tools/rule_bench.py report                     pass marks 1-3 of decision 0071

null:   the frozen A5 hosts (sample_a5), scrambled copies k = 3 and 4 (k = 1, 2 were the A5 baseline).
planet: the 0066 development draw, label planet (CP/KP), searched as observed; match = signal at the catalogue ephemeris.
inject: the 0070 long-duration copies (frozen flow hosts, seed stream "longdur", same construction as tools/longdur_bench.py).
Every periodic signal with duration/period <= 0.15 and red-noise SNR > 10.5 gets the LEO-Vetter false-alarm tests on the light
curve it was found in (analyze keep_work). Never the live data folder."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys, os, json, sqlite3, time, pathlib, signal as _sig
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from vic.config import ROOT as DATA, SWITCHES, PINK_SNR, PINK_ALONE, PINK_FILL
NULL_K = tuple(int(k) for k in os.environ.get("RB_NULL_K", "3,4").split(","))   # scrambled-copy indices (1-2 = A5 baseline, 3-4 = 0071; 5-6 fresh for 0085)

REPO = pathlib.Path(__file__).resolve().parents[1]; CAL = REPO / "ops" / "calibration"; OUT = DATA / "state" / "rulebench"
LIVE_DB = "/var/lib/vic/state/vic.db"
COLS = ("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors")


def _leo(tic, s, work, rad, teff):
    from vic import leo
    def _alarm(*_): raise TimeoutError("LEO > 180 s")
    old = _sig.signal(_sig.SIGALRM, _alarm); _sig.alarm(180)
    try:
        _, fa, fp, why = leo.compute(tic, s["rank"], work["t"], work["r"], work["sig"], s["period"], s["t0"] - 2457000.0, s["dur_h"] / 24,
                                     leo.star_dict(rad or 1.0, teff or 5700.0))
        return dict(leo_fa=[w for w in why if w.startswith("FA:")], leo_fp=[w for w in why if w.startswith("FP:")])
    except Exception as e:
        return dict(leo_error=repr(e)[:120])
    finally:
        _sig.alarm(0); _sig.signal(_sig.SIGALRM, old)


def _search(tic, lcx, lc, row):
    from vic.analyze import prepare, analyze
    d = prepare(lcx, row); _, sx, _ = analyze(tic, d, lc["meta"], row, [], keep_work=True)
    rad, teff = float(row["rad"] or 1.0), float(row["teff"] or 5700.0); out = []
    for s in sx:
        if s["kind"] != "periodic": continue
        fill = s["dur_h"] / 24 / s["period"]
        x = dict(period=s["period"], t0=s["t0"], dur_h=s["dur_h"], snr=s.get("snr"), snr_pink=s.get("snr_pink"), sde=s["sde"],
                 verdict=s["verdict"], flags=s["flags"], fill=fill, rank=s["rank"], depth_ppm=s.get("depth_ppm"),
                 demoted_by=s.get("demoted_by"), repeat_info=s.get("repeat_info"))
        if fill <= PINK_FILL and (s.get("snr_pink") or 0) > float(os.environ.get("RB_LEO_MIN", PINK_SNR)): x.update(_leo(tic, s, s["_work"], rad, teff))
        out.append(x)
    return out


def _mast_row(tic):
    """A targets-like row from MAST for a star the hunt never listed (same construction as tools/feature_store.py)."""
    import time
    from astroquery.mast import Catalogs, Observations
    fl = lambda v: None if v is None or str(v) in ("--", "nan") else float(v)
    def retry(f):
        for i in range(4):
            try: return f()
            except Exception: time.sleep(20 * (i + 1))
        raise RuntimeError("MAST failed")
    m = retry(lambda: Catalogs.query_criteria(catalog="Tic", ID=[str(tic)]))
    o = retry(lambda: Observations.query_criteria(obs_collection="TESS", target_name=str(tic), dataproduct_type="timeseries", t_exptime=[119, 121]))
    if not len(m): raise RuntimeError("not in TIC")
    m = m[0]; secs = sorted({int(v) for v in o["sequence_number"]}) if len(o) else []
    row = dict(zip(COLS, [None] * len(COLS)))
    row.update(tic=tic, priority=0.0, nsec=len(secs), tmag=fl(m["Tmag"]), teff=fl(m["Teff"]), rad=fl(m["rad"]), known_toi=0,
               ra=float(m["ra"]), dec=float(m["dec"]), sectors=",".join(map(str, secs)))
    return row


def run(mode, shard, nsh):
    if str(DATA).rstrip("/") == "/var/lib/vic": sys.exit("refusing to run against the live data folder")
    from vic.fetch import plan, download_star
    from vic import truth
    BW = os.environ.get("RB_BIWEIGHT", "1") == "1"; SWITCHES["detrend_biweight_adaptive"] = BW
    SWITCHES["biweight_search_only"] = os.environ.get("RB_SEARCH_ONLY") == "1"      # decision 0078
    ONLY = set(open(os.environ["RB_ONLY_KEYS"]).read().split()) if os.environ.get("RB_ONLY_KEYS") else None
    OUT.mkdir(parents=True, exist_ok=True); outp = OUT / f"{mode}_{shard}.jsonl"
    done = {json.loads(l)["key"] for l in open(outp)} if outp.exists() else set()
    if mode in ("null", "invert"): items = [dict(tic=x["tic"]) for x in json.load(open(CAL / "sample_a5.preregistered.json"))["sample"]]
    elif mode == "planet": items = [x for x in json.load(open(CAL / os.environ.get("RB_PLANETS", "sample_flagbench_0066.preregistered.json")))["sample"] if x["label"] in os.environ.get("RB_LABELS", "planet").split(",")]
    else: items = [dict(tic=x["tic"]) for x in json.load(open(CAL / "sample_flow.preregistered.json"))["sample"]]
    live = sqlite3.connect(f"file:{LIVE_DB}?mode=ro", uri=True)
    with ThreadPoolExecutor(8) as pool:
        for x in items[shard::nsh]:
            keys = ([f"{x['tic']}:s{k}" for k in NULL_K] if mode == "null" else [f"{x['tic']}:inv"] if mode == "invert" else
                    [f"{x['tic']}:{x['toi']}"] if os.environ.get("RB_KEY_TOI") and x.get("toi") else [f"{x['tic']}:{mode}"])   # 0083: every TOI of a star
            if all(k in done for k in keys): continue
            if ONLY is not None and not any(k in ONLY for k in keys): continue      # RB_ONLY_KEYS: subset whose result can differ from a base run
            recs = []
            try:
                r = live.execute(f"SELECT {','.join(COLS)} FROM targets WHERE tic=?", (x["tic"],)).fetchone()
                if r is None and os.environ.get("RB_MAST_ROW"): row = _mast_row(x["tic"])     # 0087: stars outside the hunt (TFOP FPs)
                elif r is None: raise RuntimeError("not in targets")
                else: row = dict(zip(COLS, r))
                if not row.get("sectors") and not os.environ.get("RB_FFI"): raise RuntimeError("no 2-minute data")   # RB_FFI=1: full-frame stars (planner uses FFI light curves)
                lc = download_star(x["tic"], plan(x["tic"], row["ra"], row["dec"], row["sectors"]), pool)
                if lc is None: raise RuntimeError("no 2-minute data")
                if mode == "null":
                    for k in NULL_K:
                        lcx = truth.scramble(lc, x["tic"], k=k)
                        recs.append(dict(key=f"{x['tic']}:s{k}", signals=_search(x["tic"], lcx, lc, row)) if lcx is not None
                                    else dict(key=f"{x['tic']}:s{k}", error="fewer than 2 sectors"))
                elif mode == "invert":       # 0085: inverted light curve (dips become bumps; the star's own systematics kept)
                    recs.append(dict(key=f"{x['tic']}:inv", signals=_search(x["tic"], truth.invert(lc), lc, row)))
                elif mode == "planet":
                    sig = _search(x["tic"], lc, lc, row)
                    m = truth.match(dict(period=x["period"], t0=x["epoch_bjd"], dur_h=x["dur_h"]), [dict(s, kind="periodic") for s in sig])
                    recs.append(dict(key=keys[0], toi=x.get("toi"), disposition=x.get("disposition"), part=x.get("part"), truth=dict(period=x["period"]),
                                     match_period=m["rec_period"], signals=sig))
                else:
                    rad, teff = float(row["rad"] or 1.0), float(row["teff"] or 5500)
                    SWITCHES["detrend_biweight_adaptive"] = False
                    from vic.analyze import prepare
                    sg = float(np.nanmedian(prepare(lc, row)["sig"])); SWITCHES["detrend_biweight_adaptive"] = BW
                    _, p0 = truth.inject(lc, rad, teff, x["tic"], p_range=(8, 25), rp_re=2.0, b_max=0.3, tag="longdur")
                    depth = 20.0 * sg / np.sqrt(max(p0["dur_h"] * 6 * max(p0["n_in_data"], 1), 1))
                    lcx, prm = truth.inject(lc, rad, teff, x["tic"], p_range=(8, 25), rp_re=float(np.sqrt(depth) * rad * 109.1), b_max=0.3, tag="longdur")
                    sig = _search(x["tic"], lcx, lc, row)
                    m = truth.match(prm, [dict(s, kind="periodic") for s in sig])
                    recs.append(dict(key=keys[0], truth=dict(period=prm["period"], dur_h=prm["dur_h"]), match_period=m["rec_period"], signals=sig))
            except Exception as e:
                recs = [dict(key=k, error=repr(e)[:200]) for k in keys if k not in done]
            with open(outp, "a") as f:
                for r_ in recs: f.write(json.dumps(r_, default=float) + "\n")


def cand_old(s): return s["verdict"] == "CANDIDATE"
def cand_new(s):
    if s["flags"] or s["fill"] > PINK_FILL: return False
    p = s.get("snr_pink") or 0
    return p > PINK_ALONE or (p > PINK_SNR and "leo_fa" in s and not s["leo_fa"])


def report():
    from scipy.stats import beta, binomtest
    import collections
    L = ["# Decision 0071 development measurement", ""]
    R = {m: [json.loads(l) for f in sorted(OUT.glob(f"{m}_*.jsonl")) for l in open(f)] for m in ("null", "planet", "inject")}
    g = [r for r in R["null"] if "error" not in r]; n = len(g)
    if n:
        for lab, fn in (("current (SDE)", cand_old), ("0071 (LEO FA)", cand_new)):
            k = sum(any(fn(s) for s in r["signals"]) for r in g); ub = float(beta.ppf(0.95, k + 1, n - k)) if k < n else 1.0
            lo = 0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1))
            v = "PASS" if ub <= 0.0041 else ("FAIL" if lo > 0.0041 else "UNRESOLVED")
            L.append(f"- D1 null ({n} scrambled copies, {len(R['null']) - n} errors): {lab}: {k} copies with a CANDIDATE = {1000*k/n:.2f} per 1,000, one-sided 95% upper {1000*ub:.2f} -> {v}")
        fired = collections.Counter(t for r in g for s in r["signals"] for t in s.get("leo_fa", []))
        L.append(f"  - LEO FA tests on null signals with red-noise SNR > 10.5 ({sum('leo_fa' in s for r in g for s in r['signals'])} signals): {dict(fired.most_common())}")
    for m in ("planet", "inject"):
        g = [r for r in R[m] if "error" not in r]
        if not g: continue
        def hit(r, fn): return any(fn(s) and r["match_period"] and abs(s["period"] - r["match_period"]) < 1e-9 for s in r["signals"])
        a = sum(hit(r, cand_old) for r in g); b = sum(hit(r, cand_new) for r in g)
        gain = sum(hit(r, cand_new) and not hit(r, cand_old) for r in g); loss = sum(hit(r, cand_old) and not hit(r, cand_new) for r in g)
        p = binomtest(loss, gain + loss, 0.5, alternative="greater").pvalue if gain + loss else 1.0
        L.append(f"- D{'2' if m == 'planet' else '3'} {m} ({len(g)}, {len(R[m]) - len(g)} errors): CANDIDATE current {a}, 0071 {b}; gained {gain}, lost {loss}; one-sided p (decrease) {p:.3f} -> {'PASS' if p >= 0.05 else 'FAIL'}")
        fired = collections.Counter(t for r in g for s in r["signals"] if r["match_period"] and abs(s["period"] - r["match_period"]) < 1e-9 for t in s.get("leo_fa", []))
        L.append(f"  - LEO FA tests firing on the matched signals: {dict(fired.most_common())}")
    out = "\n".join(L); print(out); (OUT / "RULE_REPORT.md").write_text(out + "\n")


if __name__ == "__main__":
    run(sys.argv[2], int(sys.argv[3]), int(sys.argv[4])) if sys.argv[1] == "run" else report()
