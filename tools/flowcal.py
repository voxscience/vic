"""Flow calibration (decision 0063): follow signals of known truth through every stage of Vic and record, per stage and per
check, what happened to them. Modelled on the Kepler DR25 calibration (Thompson et al. 2018, Coughlin 2017,
Christiansen 2017) and the LEO-Vetter tests (Kunimoto et al. 2025).

  python tools/flowcal.py select              draw and freeze the host stars (ops/calibration/sample_flow.preregistered.json)
  python tools/flowcal.py run [--limit N]     run every copy of every host; appends state/flowcal/flow.jsonl (resumable)
  python tools/flowcal.py report              stage funnel and per-check confusion table -> state/flowcal/FLOW_REPORT.md

Copies per host: 2 injected planets (truth.inject), 3 simulated eclipsing binaries (simfp: secondary, odd/even, grazing),
1 inverted and 1 scrambled noise copy (truth.invert / truth.scramble).
Stages recorded for each copy: search (found at the injected period or an alias? verdict, search-stage flags) and, for every
copy the search makes a CANDIDATE, review (status, every reason and warning) run on that same copy of the light curve.
Not covered here (reported as such): deep checks (pixel-level difference images, TRICERATOPS), which need pixels; they are
calibrated on real labelled objects (0058, 0062).
Hosts: stars Vic searched with no CANDIDATE, no TOI, not in the known-planet or TESS EB lists, not in the regression benchmark
or the calibration samples, Tmag 9-12.5, at least 2 sectors. Never run against the live data folder.
"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import json, sqlite3, hashlib, time, argparse, os, subprocess, pathlib, collections
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from vic.config import ROOT as DATA
from vic.db import connect
from vic.fetch import plan, download_star
from vic.analyze import prepare, analyze, stellar
from vic import truth, simfp, review

REPO = pathlib.Path(__file__).resolve().parents[1]
CAL = REPO / "ops" / "calibration"
SAMPLE = CAL / "sample_flow.preregistered.json"
OUT = DATA / "state" / "flowcal"
LIVE_DB = "/var/lib/vic/state/vic.db"
SEED, N_HOSTS = 20261225, 150
KINDS = ("planet_a", "planet_b", "eb_secondary", "eb_oddeven", "eb_grazing", "invert", "scramble")


def _guard():
    if str(DATA).rstrip("/") == "/var/lib/vic":
        sys.exit("refusing to run against the live data folder: set VIC_ROOT to a trial root")


def select():
    if SAMPLE.exists(): sys.exit(f"{SAMPLE.name} exists and is frozen; not redrawing")
    c = sqlite3.connect(f"file:{LIVE_DB}?mode=ro", uri=True)
    cand = {r[0] for r in c.execute("select distinct tic from signals where verdict='CANDIDATE'")}
    rows = c.execute("select t.tic,t.tmag,t.teff,t.rad,t.nsec from results r join targets t using(tic) "
                     "where t.known_toi is null and t.tmag between 9 and 12.5 and t.nsec>=2").fetchall()
    known = set()
    import csv
    for f in ("known.csv", "toi.csv"):
        p = pathlib.Path("/var/lib/vic/state") / f
        if p.exists():
            for r in csv.DictReader(open(p)):
                for k in ("tic", "TIC ID", "tic_id"):
                    if r.get(k): known.add(int(float(r[k]))); break
    ebs = {int(l) for l in open(CAL / "tess_ebs_tics.txt")}
    bench = {json.loads(l)["tic"] for l in open("/var/lib/vic/state/benchmark.jsonl")}
    samples = set()
    for f in CAL.glob("sample*.preregistered.json"):
        samples |= {x["tic"] for x in json.load(open(f))["sample"]}
    excl = cand | known | ebs | bench | samples
    pool = sorted(r for r in rows if r[0] not in excl)
    g = np.random.default_rng(SEED)
    pick = [pool[i] for i in sorted(g.choice(len(pool), N_HOSTS, replace=False))]
    doc = dict(decision="0063", test="FLOW", created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               population=f"{len(pool)} quiet searched stars (no CANDIDATE, no TOI, not known, not a TESS EB, not benchmark or "
                          f"calibration), Tmag 9-12.5, >= 2 sectors; {N_HOSTS} drawn with seed {SEED}",
               copies=list(KINDS),
               sample=[dict(tic=int(t), tmag=tm, teff=te, rad=ra, nsec=ns) for t, tm, te, ra, ns in pick])
    s = json.dumps(doc, indent=1, sort_keys=True); SAMPLE.write_text(s); os.chmod(SAMPLE, 0o444)
    print(len(pool), "eligible;", N_HOSTS, "drawn; sha256", hashlib.sha256(s.encode()).hexdigest())


def _gate_running():
    """True only if a Python process is running tools/gate.py as its script. (pgrep -f matched any command line that merely
    mentioned the path, e.g. a shell note, and stalled the 2026-12-23 smoke run indefinitely.)"""
    for d in pathlib.Path("/proc").glob("[0-9]*"):
        try: argv = (d / "cmdline").read_bytes().split(b"\0")
        except OSError: continue
        if len(argv) > 1 and b"python" in pathlib.Path(argv[0].decode(errors="replace")).name.encode() \
                and any(a.endswith(b"tools/gate.py") for a in argv[1:4]): return True
    return False


def _gate_timed_step():
    """True while a regression gate is in its timed step (do not compete for the GPU then)."""
    if not _gate_running(): return False
    for f in pathlib.Path("~").glob("trial-root*/state/gate_review_*.jsonl"):
        if time.time() - f.stat().st_mtime < 86400 and sum(1 for _ in open(f)) >= 168: return True
    return False


def _match(params, sx, kind):
    if kind in ("invert", "scramble"): return None
    p = dict(params)
    if kind == "eb_oddeven": p["period"] = params["period"]
    return truth.match(p, sx)


def _review(c, tic, row, lcx, s):
    """Run the review stage on this copy (the review's own download is replaced by the copy)."""
    sid = 10_000_000 + int(hashlib.sha256(f"{tic}{s['period']}".encode()).hexdigest()[:6], 16)
    c.execute("delete from signals where id=?", (sid,))
    c.execute("insert into signals(id,tic,kind,period,t0,dur_h,depth_ppm,snr,verdict) values(?,?,?,?,?,?,?,?,?)",
              (sid, tic, "periodic", s["period"], s["t0"], s["dur_h"], s["depth_ppm"], s["snr"], s["verdict"]))
    orig = review.download_star
    review.download_star = lambda *a, **k: lcx
    try:
        st, score, reasons, fit, _ = review.review_signal(c, (sid, tic, s["period"], s["t0"], s["dur_h"], s["depth_ppm"], s["snr"]), None, {})
    finally:
        review.download_star = orig
        c.execute("delete from signals where id=?", (sid,))
    keep = ("period", "depth_ppm", "rp_re", "rho_max_ratio", "flat_fraction", "depth_snr", "sector_consistency_p", "gaia_pending", "warnings")
    return dict(status=st, reasons=reasons, **{k: fit.get(k) for k in keep})


def run(limit=None):
    _guard()
    OUT.mkdir(parents=True, exist_ok=True)
    flow = OUT / "flow.jsonl"
    done = {(r["tic"], r["kind"]) for r in map(json.loads, open(flow))} if flow.exists() else set()
    hosts = json.load(open(SAMPLE))["sample"][:limit]
    c = connect()
    with ThreadPoolExecutor(8) as pool:
        for h in hosts:
            tic = h["tic"]
            if all((tic, k) in done for k in KINDS): continue
            while _gate_timed_step(): time.sleep(60)
            r = c.execute("SELECT tic,priority,nsec,tmag,teff,rad,known_toi,ra,dec,sectors FROM targets WHERE tic=?", (tic,)).fetchone()
            if not r:
                lr = sqlite3.connect(f"file:{LIVE_DB}?mode=ro", uri=True).execute(
                    "SELECT tic,priority,nsec,tmag,teff,rad,known_toi,ra,dec,sectors,nsec_total FROM targets WHERE tic=?", (tic,)).fetchone()
                c.execute("insert into targets(tic,priority,nsec,tmag,teff,rad,known_toi,ra,dec,sectors,nsec_total) values(?,?,?,?,?,?,?,?,?,?,?)", lr)
                r = lr[:10]
            row = dict(zip(("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors"), r))
            try:
                lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
            except Exception as e:
                lc = None; err = repr(e)[:200]
            if lc is None:
                with open(flow, "a") as f:
                    for k in KINDS: f.write(json.dumps(dict(tic=tic, kind=k, error=f"no light curve {err if 'err' in dir() else ''}")) + "\n")
                continue
            rad, _, teff = stellar(lc["meta"], row)
            for kind in KINDS:
                if (tic, kind) in done: continue
                while _gate_timed_step(): time.sleep(60)          # check before every copy, not only every star
                t1 = time.time()
                try:
                    if kind.startswith("planet"):
                        lcx, params = truth.inject(lc, rad, teff, tic if kind == "planet_a" else tic + 7_000_000_000)
                        params["kind"] = "planet"
                    elif kind.startswith("eb_"):
                        lcx, params = simfp.inject_eb(lc, rad, teff, tic, kind)
                    else:
                        lcx = truth.invert(lc) if kind == "invert" else truth.scramble(lc, tic); params = dict(kind=kind)
                    rec = dict(tic=tic, kind=kind, truth=params)
                    if lcx is None: rec["error"] = "copy not possible"
                    else:
                        d = prepare(lcx, row)
                        rx, sx, _ = analyze(tic, d, lc["meta"], row, [])
                        rec["cdpp_ppm"] = rx.get("cdpp_ppm")
                        m = _match(params, sx, kind)
                        if m is not None:
                            rec["search"] = m
                            hit = next((s for s in sx if s.get("kind") == "periodic" and m["recovered"] and s["period"] == m["rec_period"]), None)
                            if hit is not None and hit.get("demoted_by"): rec["search"]["demoted_by"] = hit["demoted_by"]
                        else:
                            hit = next((s for s in sx if s.get("verdict") == "CANDIDATE"), None)
                            rec["search"] = dict(false_candidates=sum(s.get("verdict") == "CANDIDATE" for s in sx),
                                                 rec_verdict=hit and hit["verdict"], rec_flags=hit and hit.get("flags"), rec_period=hit and hit["period"])
                        if hit is not None and hit.get("verdict") == "CANDIDATE":
                            rec["review"] = _review(c, tic, row, lcx, hit)
                    rec["seconds"] = round(time.time() - t1, 1)
                except Exception as e:
                    rec = dict(tic=tic, kind=kind, error=repr(e)[:300])
                with open(flow, "a") as f: f.write(json.dumps(rec, default=float) + "\n")
            c.commit()


def _wilson(k, n, z=1.96):
    """Wilson 95% interval for k of n."""
    if n == 0: return (float("nan"), float("nan"))
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (max(0.0, c - h), min(1.0, c + h))


def _lost(r):
    """Reason an injected planet found at its period was lost, or None if it reached SHORTLIST."""
    s = r["search"]
    if s.get("rec_verdict") != "CANDIDATE": return "search: " + (s.get("rec_flags") or s.get("rec_verdict") or "?")
    rv = r.get("review", {})
    if rv.get("status") == "SHORTLIST": return None
    return "review: " + "; ".join(rv.get("reasons") or [rv.get("status") or "?"])


def _judge(rows, smoke=2):
    """Pass marks F1-F5 of decision 0063, on all hosts and without the smoke-run hosts."""
    order = list(dict.fromkeys(r["tic"] for r in rows)); smoke_tics = set(order[:smoke])
    total = len(json.load(open(SAMPLE))["sample"]) * len(KINDS)
    L = ["", "## Pass marks (decision 0063)", "", f"Copies recorded: {len(rows)} of {total}. " +
         ("Complete." if len(rows) >= total else "**Run not complete: every verdict below is provisional.**"), ""]
    for label, R0 in (("all hosts", rows), (f"without the {smoke} smoke hosts", [r for r in rows if r["tic"] not in smoke_tics])):
        R = [r for r in R0 if "error" not in r]
        kind = lambda r: r["truth"].get("kind", r["kind"])
        pl = [r for r in R if kind(r) == "planet"]; found = [r for r in pl if r["search"].get("recovered")]
        sl = sum(_lost(r) is None for r in pl); lo, hi = _wilson(sl, len(pl))
        L += [f"### {label}", "", "| Test | Result | Pass mark | Verdict |", "|---|---|---|---|",
              f"| F1 completeness | {sl} of {len(pl)} injected planets at SHORTLIST ({lo:.1%}-{hi:.1%}); {len(found)} found at their period | measured only | - |"]
        # F3: per-check false-flag rate on planets found at their period
        fire = collections.Counter()
        for r in found:
            ks = {"search: " + f for f in (r["search"].get("rec_flags") or "").split(",") if f} if isinstance(r["search"].get("rec_flags"), str) \
                else {"search: " + f for f in (r["search"].get("rec_flags") or [])}
            ks |= {"review: " + x.split(":")[0].split("(")[0].strip()[:48] for x in r.get("review", {}).get("reasons", [])}
            fire.update(ks)
        bad = []
        for ch, k in fire.most_common():
            n = len(found); lo3, hi3 = _wilson(k, n)
            v = "too few" if n < 50 else ("FAIL" if k / n > 0.02 else "pass")
            if v == "FAIL": bad.append(ch)
            L.append(f"| F3 {ch} | fires on {k} of {n} planets ({k / n:.1%}; 95% up to {hi3:.1%}) | <= 2% | {v} |")
        if not fire: L.append(f"| F3 all checks | none fired on {len(found)} planets | <= 2% | {'too few' if len(found) < 50 else 'pass'} |")
        strong = [r for r in found if (r["search"].get("rec_snr") or 0) >= 12]
        passing = [c.split(": ", 1)[1] for c in fire if c not in bad and len(found) >= 50]
        f2 = [r for r in strong if _lost(r)]
        f2x = [r for r in f2 if not any(c in _lost(r) for c in passing)]
        L.append(f"| F2 strong planets kept | {len(f2)} of {len(strong)} with SNR >= 12 lost; {len(f2x)} not through a check that passes F3 | 0 | "
                 f"{'no data' if not strong else ('pass' if not f2x else 'FAIL')} |")
        rep = sum(bool(r["search"].get("demoted_by")) and _lost(r) is not None for r in pl)   # demoted by a later signal (A2)
        L.append(f"| F3b self-demotion | {rep} of {len(found)} found planets demoted by a later signal and lost | 0 | {'no data' if not found else ('pass' if rep == 0 else 'FAIL')} |")
        for k in ("eb_secondary", "eb_oddeven", "eb_grazing"):
            E = [r for r in R if kind(r) == k]; e = sum(r.get("review", {}).get("status") == "SHORTLIST" for r in E)
            L.append(f"| F4 {k} | {e} of {len(E)} at SHORTLIST | 0 | {'no data' if not E else ('pass' if e == 0 else 'FAIL')} |")
        for k, lim in (("scramble", None), ("invert", 0.03)):
            N = [r for r in R if kind(r) == k]; c = sum(r["search"]["false_candidates"] > 0 for r in N)
            s_ = sum(r.get("review", {}).get("status") == "SHORTLIST" for r in N); lo5, hi5 = _wilson(c, len(N))
            ok = s_ == 0 and (c < 3 if lim is None else lo5 <= lim)
            L.append(f"| F5 {k} | {c} of {len(N)} CANDIDATE ({lo5:.1%}-{hi5:.1%}), {s_} SHORTLIST | "
                     f"{'< 3 CANDIDATE' if lim is None else '95% lower bound <= 3%'}, 0 SHORTLIST | {'no data' if not N else ('pass' if ok else 'FAIL')} |")
        for r in strong:
            if _lost(r): L.append(f"| F2 loss | TIC {r['tic']} {r['kind']} SNR {r['search']['rec_snr']:.1f}: {_lost(r)[:90]} | - | - |")
        L.append("")
    return L


def report():
    rows = [json.loads(l) for l in open(OUT / "flow.jsonl")]
    by = collections.defaultdict(list)
    for r in rows: by[r["truth"]["kind"] if "truth" in r else r["kind"]].append(r)
    L = [f"# Flow calibration (decision 0063) - {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}", "",
         f"Copies: {len(rows)} on {len({r['tic'] for r in rows})} host stars. Errors: {sum('error' in r for r in rows)}.", "",
         "## Stage funnel", "", "| Copy type | Copies | Found at its period | CANDIDATE after search | SHORTLIST after review |", "|---|---|---|---|---|"]
    for k in ("planet", "eb_secondary", "eb_oddeven", "eb_grazing", "invert", "scramble"):
        R = [r for r in by.get(k, []) if "error" not in r]; n = len(R)
        if not n: continue
        if k in ("invert", "scramble"):
            fc = sum(r["search"]["false_candidates"] > 0 for r in R)
            sl = sum(r.get("review", {}).get("status") == "SHORTLIST" for r in R)
            L.append(f"| {k} (noise) | {n} | - | {fc} ({fc / n:.1%}) | {sl} ({sl / n:.1%}) |")
        else:
            f_ = sum(r["search"]["recovered"] for r in R); cd = sum(r["search"]["rec_verdict"] == "CANDIDATE" for r in R)
            sl = sum(r.get("review", {}).get("status") == "SHORTLIST" for r in R)
            L.append(f"| {k} | {n} | {f_} ({f_ / n:.1%}) | {cd} ({cd / n:.1%}) | {sl} ({sl / n:.1%}) |")
    L += ["", "For planets the right-hand columns are completeness (higher is better); for binaries and noise they are the",
          "share that got through (lower is better).", "",
          "## Per-check table: how often each check fires, by copy type (copies found at their period)", ""]
    checks = collections.Counter()
    fired = collections.defaultdict(collections.Counter); base = collections.Counter()
    for k, R in by.items():
        for r in R:
            if "error" in r or not r.get("search", {}).get("recovered"): continue
            base[k] += 1
            rf = r["search"].get("rec_flags") or []
            for fl in (rf.split(",") if isinstance(rf, str) else rf):      # stored as the comma-joined string (bug: was counted per character)
                if fl: fired[k]["search: " + fl] += 1; checks["search: " + fl] += 1
            for rs in r.get("review", {}).get("reasons", []):
                key = "review: " + rs.split(":")[0].split("(")[0].split(" only ")[0].strip()[:48]
                fired[k][key] += 1; checks[key] += 1
    kinds = [k for k in ("planet", "eb_secondary", "eb_oddeven", "eb_grazing") if base[k]]
    L += ["| Check | " + " | ".join(f"{k} (n={base[k]})" for k in kinds) + " |", "|---" * (len(kinds) + 1) + "|"]
    for ch, _ in checks.most_common():
        L.append(f"| {ch} | " + " | ".join(f"{fired[k][ch] / base[k]:.0%}" for k in kinds) + " |")
    L += ["", "Read across: on planets a check should fire rarely (false flags; trust standard A4: at most 2%); on the binary",
          "type it targets it should fire often (catch rate). Review reasons apply only to copies that reached review.", "",
          "Not covered: deep checks (difference images, TRICERATOPS) need pixels; see the 0058/0062 calibrations."]
    L += _judge(rows)
    (OUT / "FLOW_REPORT.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=("select", "run", "report")); ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    {"select": select, "run": lambda: run(a.limit), "report": report}[a.cmd]()
