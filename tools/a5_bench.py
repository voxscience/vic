"""Trust test A5 at a size that can be judged (decision 0069): >= 2,000 scrambled and 1,000 inverted noise copies.
At the 4.1 per 1,000 limit, PASS needs the 95% upper bound below the limit, which needs >= 730 copies with no false CANDIDATE.
The gate's ~100 copies per type can only show FAIL or UNRESOLVED.

  python tools/a5_bench.py select     draw and freeze 1,000 hosts (ops/calibration/sample_a5.preregistered.json)
  python tools/a5_bench.py run        2 scrambled (k = 1, 2; k = 0 is the hunt's own) + 1 inverted copy per host; search only;
                                      appends state/a5/a5.jsonl (resumable)
  python tools/a5_bench.py report     rates per copy and per detection, scrambled and inverted separately, 95% intervals, verdict

Hosts: as the flow calibration (quiet searched stars: no CANDIDATE, no TOI, not known, not a TESS EB, not in the benchmark or any
calibration sample, Tmag 9-12.5) but >= 3 sectors so that two independent sector permutations exist. Scrambling reassigns whole
sectors to each other's time slots (truth.scramble); LEO-Vetter scrambles orbits within sectors instead (Kunimoto et al. 2025),
and dropped inversion for TESS (scattered light is not time-symmetric), so inverted copies are reported separately as a weaker
control. Code under test: the working tree's default switches (record the commit with the result). Never the live data folder."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys, json, sqlite3, hashlib, time, os, pathlib, csv
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from vic.config import ROOT as DATA

REPO = pathlib.Path(__file__).resolve().parents[1]; CAL = REPO / "ops" / "calibration"
SAMPLE = CAL / "sample_a5.preregistered.json"; OUT = DATA / "state" / "a5"
LIVE_DB = "/var/lib/vic/state/vic.db"; SEED, N_HOSTS = 20261229, 1000


def select():
    if SAMPLE.exists(): sys.exit(f"{SAMPLE.name} exists and is frozen; not redrawing")
    c = sqlite3.connect(f"file:{LIVE_DB}?mode=ro", uri=True)
    cand = {r[0] for r in c.execute("select distinct tic from signals where verdict='CANDIDATE'")}
    rows = c.execute("select t.tic,t.tmag,t.nsec from results r join targets t using(tic) "
                     "where t.known_toi is null and t.tmag between 9 and 12.5 and t.nsec>=3").fetchall()
    known = set()
    for f in ("known.csv", "toi.csv"):
        p = pathlib.Path("/var/lib/vic/state") / f
        if p.exists():
            for r in csv.DictReader(open(p)):
                for k in ("tic", "TIC ID", "tic_id"):
                    if r.get(k): known.add(int(float(r[k]))); break
    ebs = {int(l) for l in open(CAL / "tess_ebs_tics.txt")}
    bench = {json.loads(l)["tic"] for l in open("/var/lib/vic/state/benchmark.jsonl")}
    samples = set()
    for f in CAL.glob("sample*.preregistered.json"): samples |= {x["tic"] for x in json.load(open(f))["sample"]}
    excl = cand | known | ebs | bench | samples          # built once (inside the generator it was rebuilt per row: 13 min, killed)
    pool = sorted(r for r in rows if r[0] not in excl)
    g = np.random.default_rng(SEED); pick = [pool[i] for i in sorted(g.choice(len(pool), N_HOSTS, replace=False))]
    doc = dict(decision="0069 (A5 at a resolvable size)", test="A5", created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               population=f"{len(pool)} quiet searched stars, Tmag 9-12.5, >= 3 sectors, excluding CANDIDATE stars, TOIs, known planets, "
                          f"TESS EBs, the benchmark and every earlier calibration sample; {N_HOSTS} drawn with seed {SEED}",
               copies=["scramble k=1", "scramble k=2", "invert"], limit="4.1 per 1,000 scrambled (2e15cd4 baseline), judged by 0069",
               sample=[dict(tic=int(t), tmag=tm, nsec=ns) for t, tm, ns in pick])
    s = json.dumps(doc, indent=1, sort_keys=True); SAMPLE.write_text(s); os.chmod(SAMPLE, 0o444)
    print(len(pool), "eligible;", N_HOSTS, "drawn; sha256", hashlib.sha256(s.encode()).hexdigest())


def run():
    if str(DATA).rstrip("/") == "/var/lib/vic": sys.exit("refusing to run against the live data folder")
    from vic.fetch import plan, download_star
    from vic.analyze import prepare, analyze
    from vic import truth, campaign
    sys.path.insert(0, str(REPO / 'tools')); from flowcal import _gate_timed_step
    S = json.load(open(SAMPLE))["sample"]; OUT.mkdir(parents=True, exist_ok=True); outp = OUT / "a5.jsonl"
    if os.environ.get("A5_SHARD"):       # "i/n": hosts i, i+n, ... into a5_s<i>.jsonl (parallel runs; concatenate before report)
        i, n = map(int, os.environ["A5_SHARD"].split("/")); S = S[i::n]; outp = OUT / f"a5_s{i}.jsonl"
    done = {(json.loads(l)["tic"], json.loads(l)["copy"]) for l in open(outp)} if outp.exists() else set()
    live = sqlite3.connect(f"file:{LIVE_DB}?mode=ro", uri=True)
    with ThreadPoolExecutor(12) as pool:
        for x in S:
            while _gate_timed_step(): time.sleep(60)            # as the flow calibration: never compete with a gate's timed step
            copies = [c for c in ("scramble1", "scramble2", "invert") if (x["tic"], c) not in done]
            if not copies: continue
            recs = []
            try:
                row = dict(zip(campaign.COLS, live.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (x["tic"],)).fetchone()))
                lc = download_star(x["tic"], plan(x["tic"], row["ra"], row["dec"], row["sectors"]), pool)
                if lc is None: raise RuntimeError("no light curve")
                for c in copies:
                    t1 = time.time()
                    lcx = truth.invert(lc) if c == "invert" else truth.scramble(lc, x["tic"], k=int(c[-1]))
                    if lcx is None: recs.append(dict(tic=x["tic"], copy=c, error="fewer than 2 sectors in the light curve")); continue
                    _, sx, _ = analyze(x["tic"], prepare(lcx, row), lc["meta"], row, [])
                    per = [s for s in sx if s["kind"] == "periodic"]
                    recs.append(dict(tic=x["tic"], copy=c, n_signals=len(per), n_candidate=sum(s["verdict"] == "CANDIDATE" for s in per),
                                     candidates=[dict(period=s["period"], snr_pink=s.get("snr_pink"), sde=s["sde"]) for s in per if s["verdict"] == "CANDIDATE"],
                                     # 0107: every signal the LEO gate judged, so any gate subset can be re-applied offline
                                     leo=[dict(period=s["period"], snr_pink=s.get("snr_pink"), verdict=s["verdict"], flags=s.get("flags"), fill=s.get("fill"),
                                               leo_fa=s.get("leo_fa")) for s in per if s.get("leo_fa") is not None],
                                     seconds=round(time.time() - t1, 1)))
            except Exception as e:
                recs = [dict(tic=x["tic"], copy=c, error=repr(e)[:200]) for c in copies]
            with open(outp, "a") as f:
                for r in recs: f.write(json.dumps(r, default=float) + "\n")


def report():
    from scipy.stats import beta
    R = [json.loads(l) for l in open(OUT / "a5.jsonl")]
    def wil(k, n, z=1.96):
        p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
        return max(0, c - h), min(1, c + h)
    L = ["# A5 noise false-alarm rate (decision 0069)", "", f"Copies recorded: {len(R)}; errors: {sum('error' in r for r in R)}", "",
         "| Copy type | Copies | Copies with a CANDIDATE | Rate per 1,000 (95% Wilson) | One-sided 95% upper bound | Verdict vs 4.1 per 1,000 |", "|---|---|---|---|---|---|"]
    for lab, sel in (("scrambled", lambda r: r["copy"].startswith("scramble")), ("inverted", lambda r: r["copy"] == "invert")):
        g = [r for r in R if sel(r) and "error" not in r]; n = len(g); k = sum(r["n_candidate"] > 0 for r in g)
        if not n: continue
        lo, hi = wil(k, n); ub = float(beta.ppf(0.95, k + 1, n - k)) if k < n else 1.0
        v = "PASS" if ub <= 0.0041 else ("FAIL" if lo > 0.0041 else "UNRESOLVED")
        L.append(f"| {lab} | {n} | {k} | {1000*k/n:.2f} ({1000*lo:.2f}-{1000*hi:.2f}) | {1000*ub:.2f} | {v if lab == 'scrambled' else v + ' (weaker control)'} |")
    out = "\n".join(L); print(out); (OUT / "A5_REPORT.md").write_text(out + "\n")


if __name__ == "__main__":
    {"select": select, "run": run, "report": report}[sys.argv[1]]()
