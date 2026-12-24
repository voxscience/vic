"""Regression gate (council report, audit control 5). Every method change must pass before it goes live.

  .venv\\Scripts\\python.exe tools\\gate.py            run the gate against state/gate/baseline.json
  .venv\\Scripts\\python.exe tools\\gate.py --baseline  run it and store the result as the new baseline
                                                      (only for an accepted change, recorded in docs/decisions)

Checks:
 1. unit tests (pytest);
 2. review regression: the second-pass review on 168 known TOIs recovered by the detector (tools/review_bench.py)
    must pass at least `review_min` of them;
 3. truth set: 100 fixed TOI-host stars (lowest TIC IDs of the 2026-12-13 benchmark), each searched as an
    injected-planet copy, an inverted copy and a sector-scrambled copy with the live pipeline. Injection recovery
    (as CANDIDATE) must not fall, and false CANDIDATEs in inverted + scrambled copies must not rise, by more than
    2 sigma (binomial / Poisson) against the baseline.
 4. the five numbers of decision 0011 on the benchmark stars: completeness C by expected SNR (LEO-style injections);
    scrambled and inverted escapes per 1,000 copies by SNR; known TOIs found and kept (of 210); GOLD/SILVER membership
    with the criteria each signal falls short on; runtime. C, escapes and known TOIs may not get worse by more than
    2 sigma (known TOIs: 4) against state/gate/baseline_v3.json. Membership changes are listed for the operator.
Writes state/gate/<utc>-<commit>.json and docs/gate/<utc>-<commit>.md (commit the report)."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import ROOT as DATA
import sys, json, os, subprocess, pathlib, time, math, sqlite3
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vic.provenance import Run, git_state
from vic.db import connect
from vic.fetch import plan, download_star
from vic.analyze import prepare, analyze, stellar
from vic.known import load as load_known
from vic import truth, numbers, campaign, loss_cause
from vic.config import CAND_SNR, CAND_SDE
from vic.known import alias
from vic.ops.store import NetworkError
from vic.config import settings_hash, TRIAL_SWITCHES

GATE = DATA / "state" / "gate"; DOCS = ROOT / "docs" / "gate"
REVIEW_MIN = 140      # 144/168 measured 2026-12-13 with the fixed review rules; tolerance 4
N_TRUTH = 100
COPIES = dict(inject=5, scramble=5, invert=1)      # decision 0011 copies per star, on the N_TRUTH stars

def get_star(tic, row, pool, tries=4):
    for i in range(tries):
        try: return download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
        except NetworkError:
            if i == tries - 1: raise
            time.sleep(30 * (i + 1))

def pytest_ok():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", str(ROOT / "tests")], capture_output=True, text=True)
    L = r.stdout.strip().splitlines(); bad = [l for l in L if l.startswith(("FAILED", "ERROR"))]      # name them: a test that fails now and then cannot be found later
    return r.returncode == 0, "; ".join([L[-1]] + bad)[:900].replace("|", "/") if L else r.stderr[-300:]

def review_degraded(pending, n):
    """Decision 0060 A6: more than 5% of reviews without a Gaia answer means the gate ran degraded."""
    return pending > 0.05 * max(n, 1)

def review_check(tag):
    out = f"gate_review_{tag}.jsonl"
    p = DATA / "state" / out
    if p.exists(): p.unlink()
    for attempt in range(3):                       # download failures are tried again, not counted as rejections
        subprocess.run([sys.executable, "-W", "ignore", str(ROOT / "tools" / "review_bench.py"), out], capture_output=True, text=True)
        L = [json.loads(l) for l in open(p)]; good = [x for x in L if x["status"] != "ERROR"]
        if len(good) == len(L): break
        p.write_text("".join(json.dumps(x) + "\n" for x in good))
    L = [x for x in L if x["status"] not in ("SKIP", "ERROR")]
    passed = sum(x["status"] in ("SHORTLIST", "CAUTION", "UPDATE") for x in L)
    # decision 0050: Gaia no longer blocks the gate; reviews that ran without a Gaia answer are counted and shown
    # decision 0060 A6: a gate cannot pass in degraded mode. If more than 5% of reviews ran without a Gaia answer, the neighbour and
    # stellar-radius checks were not exercised, so the review step fails (rerun when the archive answers).
    pending = sum(bool(x.get("gaia_pending")) for x in L)
    degraded = review_degraded(pending, len(L))
    return dict(reviewed=len(L), passed=passed, ok=passed >= REVIEW_MIN and not degraded, gaia_pending=pending, degraded=degraded)

def truth_set(run, c):
    bench = [json.loads(l) for l in open(DATA / "state" / "benchmark.jsonl")]
    tics = sorted({b["tic"] for b in bench})[:N_TRUTH]
    known = load_known()
    res = dict(inject=0, inject_found=0, inject_candidate=0, invert=0, invert_fc=0, scramble=0, scramble_fc=0)
    with ThreadPoolExecutor(12) as pool:
        for tic in tics:
            r = c.execute("SELECT tic,priority,nsec,tmag,teff,rad,known_toi,ra,dec,sectors FROM targets WHERE tic=?", (tic,)).fetchone()
            if not r: continue
            row = dict(zip(("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors"), r))
            lc = get_star(tic, row, pool)
            if lc is None: continue
            rad, _, teff = stellar(lc["meta"], row)
            kn = known.get(tic, [])
            lci, params = truth.inject(lc, rad, teff, tic)
            d = prepare(lci, row)
            if len(d["t"]) >= 500:
                rx, sx, _ = analyze(tic, d, lc["meta"], row, kn)
                m = truth.match(params, sx)
                truth.record_injection(c, run.id, tic, params, row, rx["cdpp_ppm"], sx, rx.get("peak1"))
                res["inject"] += 1; res["inject_found"] += m["recovered"]
                res["inject_candidate"] += int(m["recovered"] and m["rec_verdict"] == "CANDIDATE")
            lcm = truth.mask_known_raw(lc, kn)
            for method, lcx in (("invert", truth.invert(lcm)), ("scramble", truth.scramble(lcm, tic))):
                if lcx is None: continue
                d = prepare(lcx, row)
                if len(d["t"]) < 500: continue
                rx, sx, _ = analyze(tic, d, lc["meta"], row, kn)
                res[method] += 1; res[f"{method}_fc"] += truth.record_falsealarms(c, run.id, tic, method, sx)
                truth.record_nullpeak(c, run.id, tic, method, rx, d)
            run.log("gate_star", tic=tic, **res)
    return res

def five_numbers(run, c, tag):
    """Decision 0011 numbers on the benchmark stars. Copies go to a scratch database kept beside the gate result."""
    t_all = time.time(); bench = [json.loads(l) for l in open(DATA / "state" / "benchmark.jsonl")]
    objs = {}
    for b in bench:
        if "obj" in b: objs.setdefault(b["tic"], []).append(b)
    first = set(sorted({b["tic"] for b in bench})[:N_TRUTH]); s = connect(GATE / f"{tag}.db"); known = load_known()
    found, kept, lost, n_search, t_search = 0, 0, [], 0, 0.0
    with ThreadPoolExecutor(12) as pool, ThreadPoolExecutor(3) as prep:
        for i, tic in enumerate(sorted({b["tic"] for b in bench})):
            r = c.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (tic,)).fetchone()
            if not r: continue
            row = dict(zip(campaign.COLS, r)); lc = get_star(tic, row, pool)
            if lc is None: continue
            dp = prepare(lc, row); rx, sigs, _ = analyze(tic, dp, lc["meta"], row, []); n_search += 1; t_search += rx["seconds"]
            for b in objs.get(tic, []):
                hit = [x for x in sigs if x["kind"] == "periodic" and alias(x["period"], b["P"]) == ""]
                found += bool(hit); ok = bool(hit) and hit[0]["verdict"] == "CANDIDATE"; kept += ok
                if not ok:   # trust test A1: a specific cause with its numbers for every loss (vic/loss_cause.py)
                    lc_ = loss_cause.cause(dp, sigs, b["P"], CAND_SNR, CAND_SDE, rx)
                    lost.append(dict(obj=b["obj"], tic=tic, P=b["P"], why=lc_["cause"], detail={k: v for k, v in lc_.items() if k != "cause"}))
            if tic in first:
                todo = [(m, k) for m, n in COPIES.items() for k in range(n)]
                jobs = ((lambda x=x: next(campaign.copies(lc, row, known.get(tic, []), [x]))) for x in todo)
                for m, k, d, p, kn in campaign.ahead(jobs, 4, prep):
                    sec, _ = campaign.run_copy(s, run.id, row, lc["meta"], m, k, d, p, kn); n_search += sec > 0; t_search += sec
            run.log("gate_star_v3", tic=tic, found=found, kept=kept)
    out = dict(completeness=numbers.completeness(s, "1"), outcomes=numbers.outcomes(s, "1"), scramble=numbers.escapes(s, "scramble", "1"),
               invert=numbers.escapes(s, "invert", "1"), known=dict(objects=sum(map(len, objs.values())), found=found, kept=kept, lost=lost),
               runtime=dict(searches=n_search, search_s=round(t_search, 1), s_per_search=round(t_search / max(n_search, 1), 3), part4_s=round(time.time() - t_all)))
    s.execute("PRAGMA journal_mode=DELETE"); s.close(); return out

def evidence(tag, base):
    """GOLD/SILVER membership now, why each SILVER/BRONZE falls short, and what changed since the baseline."""
    out = GATE / f"{tag}-evidence"
    r = subprocess.run([sys.executable, "-W", "ignore", str(ROOT / "tools" / "evidence_standard.py")], capture_output=True, text=True,
                       env=dict(os.environ, VIC_EVIDENCE_OUT=str(out)))
    if r.returncode: return dict(error=(r.stderr or r.stdout)[-400:])
    cards = json.load(open(out / "scorecards.json"))["cards"]
    now_ = {str(x["signal_id"]): dict(tic=x["tic"], tier=x["tier"], short=[f"{k}:{x['results'][k]}" for k in x["short_of_gold"]]) for x in cards}
    ref = (base or {}).get("tiers", {}).get("members")
    if ref is None:
        p = DATA / "state" / "evidence" / "scorecards.json"
        ref = {str(x["signal_id"]): dict(tic=x["tic"], tier=x["tier"], short=[]) for x in json.load(open(p))["cards"]} if p.exists() else {}
    moved = [dict(signal_id=k, tic=v["tic"], was=v["tier"], now=now_.get(k, {}).get("tier", "gone"), why=now_.get(k, {}).get("short", []))
             for k, v in ref.items() if now_.get(k, {}).get("tier") != v["tier"]]
    return dict(counts={t: sum(x["tier"] == t for x in now_.values()) for t in ("GOLD", "SILVER", "BRONZE")}, members=now_, changed=moved)

def leaks(db, tol=0.01):
    """Null-copy CANDIDATEs at a catalogued period of their own host (ratio 1, 1/2 or 2 within tol). Decision 0095."""
    if not db or not _p.Path(db).exists(): return 0
    kn = load_known(); n = 0
    s = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    for tic, P in s.execute("SELECT tic, period FROM tces WHERE verdict='CANDIDATE' AND source IN ('scramble','invert')"):
        if P and any(k.get("period") and any(abs(P / (float(k["period"]) * m) - 1) < tol for m in (1, 0.5, 2)) for k in kn.get(tic, [])):
            n += 1
    return n

def compare_v3(now_, base):
    if base is None: return {}, True
    b = base["five"]; ch = {}
    def tot(x): L = [r for r in x["completeness"] if r["snr"] not in ("0-5", "5-7", "7-8", "8-9")]; return sum(r["recovered"] for r in L), sum(r["injected"] for r in L)
    (k, n), (k0, n0) = tot(now_), tot(b); p0 = k0 / max(n0, 1); sd = math.sqrt(max(p0 * (1 - p0) * (1 / max(n, 1) + 1 / max(n0, 1)), 1e-9))
    ch["completeness_snr_9_up"] = dict(now=round(k / max(n, 1), 3), baseline=round(p0, 3), ok=k / max(n, 1) >= p0 - 2 * sd)
    fa = lambda x: sum(r["candidates"] for m in ("scramble", "invert") for r in x[m]["bins"])
    # decision 0095 (L36): a CANDIDATE in a null copy at the period of the host's own catalogued object is that object's real
    # signal surviving the catalogue-ephemeris mask (ephemeris drift), not a false alarm of the search. Counted and reported as a
    # leak, excluded from the escape count on both sides of the comparison.
    lk_now, lk_base = leaks(now_.get("_db")), (leaks(GATE / f"{base['utc']}.db") if base.get("utc") else 0)
    ch["escapes"] = dict(now=fa(now_) - lk_now, baseline=fa(b) - lk_base, leaks_now=lk_now, leaks_baseline=lk_base,
                         ok=fa(now_) - lk_now <= fa(b) - lk_base + 2 * math.sqrt(max(fa(b) - lk_base, 1)))
    for x in ("found", "kept"): ch[f"known_{x}"] = dict(now=now_["known"][x], baseline=b["known"][x], ok=now_["known"][x] >= b["known"][x] - 4)
    return ch, all(v["ok"] for v in ch.values())

def compare(res, base):
    checks = {}
    if base is None:
        return {"baseline": "none: this run becomes the baseline"}, True
    n, k = res["inject"], res["inject_candidate"]
    p0 = base["truth"]["inject_candidate"] / max(base["truth"]["inject"], 1)
    sd = math.sqrt(max(p0 * (1 - p0) / max(n, 1), 1e-9))
    rate = k / max(n, 1)
    checks["injection_recovery"] = dict(now=round(rate, 3), baseline=round(p0, 3), ok=rate >= p0 - 2 * sd)
    fc = res["invert_fc"] + res["scramble_fc"]; fc0 = base["truth"]["invert_fc"] + base["truth"]["scramble_fc"]
    checks["false_candidates"] = dict(now=fc, baseline=fc0, ok=fc <= fc0 + 2 * math.sqrt(max(fc0, 1)))
    return checks, all(v["ok"] for v in checks.values())

def main():
    make_baseline = "--baseline" in sys.argv
    if make_baseline and TRIAL_SWITCHES:
        sys.exit("a trial run cannot become the baseline: commit the switch on, then run the gate")
    commit, dirty, branch = git_state()
    tag = f"{time.strftime('%Y%m%dT%H%MZ', time.gmtime())}-{commit[:12]}" + ("-trial-" + "-".join(TRIAL_SWITCHES) if TRIAL_SWITCHES else "")
    GATE.mkdir(parents=True, exist_ok=True); DOCS.mkdir(parents=True, exist_ok=True)
    with Run("gate", note="baseline" if make_baseline else "") as run:
        c = connect()
        # decision 0056: unit tests, the known-TOI review and the truth set are independent and none is timed, so they run
        # side by side; the timed five numbers still run alone afterwards (the operator script pauses the live hunt for them).
        t0 = time.time()
        with ThreadPoolExecutor(2) as side:
            f_tests, f_review = side.submit(pytest_ok), side.submit(review_check, tag)
            tr = truth_set(run, c)
            (t_ok, t_msg), rv = f_tests.result(), f_review.result()
        bpath = GATE / "baseline.json"
        base = json.load(open(bpath)) if bpath.exists() else None
        checks, cmp_ok = compare(tr, base)
        b3path = GATE / "baseline_v3.json"; b3 = json.load(open(b3path)) if b3path.exists() else None
        five = five_numbers(run, c, tag); five["_db"] = str(GATE / f"{tag}.db"); tiers = evidence(tag, b3); ch3, ok3 = compare_v3(five, b3)
        checks.update(ch3); ok = t_ok and rv["ok"] and cmp_ok and ok3; minutes = (time.time() - t0) / 60
        out = dict(utc=tag, commit=commit, branch=branch, settings_hash=settings_hash(), run_id=run.id,
                   trial_switches=TRIAL_SWITCHES,
                   unit_tests=dict(ok=t_ok, summary=t_msg), review=rv, truth=tr, checks=checks, five=five, tiers=tiers,
                   minutes=round(minutes, 1), passed=ok)
        (GATE / f"{tag}.json").write_text(json.dumps(out, indent=1))
        run.output(GATE / f"{tag}.json", "gate result")
        if make_baseline or base is None:
            bpath.write_text(json.dumps(out, indent=1)); run.output(bpath, "gate baseline")
        if ok and (make_baseline or b3 is None) and not TRIAL_SWITCHES:
            b3path.write_text(json.dumps(out, indent=1)); run.output(b3path, "gate baseline v3")
        kn, rt, tc = five["known"], five["runtime"], tiers.get("counts", {})
        md = [f"# Gate {tag}", "", f"Commit {commit} on {branch}; settings hash {settings_hash()}; run {run.id}.", "",
              *([f"TRIAL with switches on: {', '.join(TRIAL_SWITCHES)}. Evidence for a decision only; does not certify "
                 "production (tools/gate_status.py ignores trials).", ""] if TRIAL_SWITCHES else []),
              f"Result: **{'PASSED' if ok else 'FAILED'}**", "", "| Check | Value | Pass |", "| --- | --- | --- |",
              f"| Unit tests | {t_msg} | {t_ok} |",
              f"| Known-TOI review | {rv['passed']} of {rv['reviewed']} pass (minimum {REVIEW_MIN})"
              + (f"; {rv['gaia_pending']} reviewed without a Gaia answer (archive down)" if rv.get("gaia_pending") else "")
              + ("; FAILED: more than 5% of reviews without Gaia (decision 0060 A6)" if rv.get("degraded") else "") + f" | {rv['ok']} |",
              f"| Injections recovered as CANDIDATE | {tr['inject_candidate']} of {tr['inject']} (any verdict: {tr['inject_found']}) | {checks.get('injection_recovery', {}).get('ok', 'baseline')} |",
              f"| False CANDIDATEs, inverted copies | {tr['invert_fc']} in {tr['invert']} stars | {checks.get('false_candidates', {}).get('ok', 'baseline')} |",
              f"| False CANDIDATEs, scrambled copies | {tr['scramble_fc']} in {tr['scramble']} stars | (combined above) |",
              *[f"| {k} (decision 0011) | {v['now']} (baseline {v['baseline']}) | {v['ok']} |" for k, v in ch3.items()],
              "", "## The five numbers (decision 0011)", "", "1. Completeness by expected SNR", "", *numbers.completeness_md(five["completeness"]), "",
              "   Outcomes: " + ", ".join(f"{k} {v}" for k, v in five["outcomes"].items()) + ".", "",
              "2. Escapes: CANDIDATEs in null copies", "", *numbers.escapes_md(five["scramble"], five["invert"]), "",
              f"   Total per 1,000 copies: scrambled {numbers.f(five['scramble']['total_per_1000'])}, inverted {numbers.f(five['invert']['total_per_1000'])}.", "",
              f"3. Known TOIs: {kn['found']} found, {kn['kept']} kept as CANDIDATE, of {kn['objects']}.", "",
              "4. Evidence tiers: " + (", ".join(f"{k} {v}" for k, v in tc.items()) if tc else f"not computed ({tiers.get('error')})") + ".", "",
              *[f"   - TIC {x['tic']} (signal {x['signal_id']}): {x['was']} -> {x['now']}; {', '.join(x['why']) or '-'}" for x in tiers.get("changed", [])],
              *[f"   - SILVER TIC {x['tic']} (signal {k}), short of GOLD on: {', '.join(x['short'])}" for k, x in tiers.get("members", {}).items() if x["tier"] == "SILVER"], "",
              f"5. Runtime: {rt['s_per_search']} s per search over {rt['searches']} searches; whole gate {minutes:.0f} min."]
        (DOCS / f"{tag}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        run.output(DOCS / f"{tag}.md", "gate report")
        print("\n".join(md))
        run.count("passed", int(ok))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
