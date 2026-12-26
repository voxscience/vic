"""Candidate re-sweep dry run (hunt readiness, docs/HUNT_READINESS.md): search stars that hold candidates in the live database
again with the release-candidate code, search only, in a trial root, and compare with what the live database holds.
Nothing is written to the live database (read-only connection; refuses the live data folder as root).

  python tools/resweep.py freeze OUT.json      list the stars (review-stage first, then other CANDIDATE stars) with sha256
  python tools/resweep.py run LIST.json OUT.jsonl SHARD NSHARDS [review|all]
  python tools/resweep.py report OUT.jsonl     old status vs new verdict, matched by period (ratio 1, 1/2, 2 within 0.2%)"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys, json, sqlite3, hashlib, time, collections
from concurrent.futures import ThreadPoolExecutor

LIVE_DB = "/var/lib/vic/state/vic.db"
REVIEW_STAGE = ("SHORTLIST", "STRONG", "OUTBOX", "CAUTION", "UPDATE", "CHECK_PRIOR", "INCOMPLETE")


def live():
    return sqlite3.connect(f"file:{LIVE_DB}?mode=ro", uri=True)


def freeze(out):
    c = live()
    rev = sorted({r[0] for r in c.execute(f"select distinct tic from reviews where status in ({','.join('?' * len(REVIEW_STAGE))})", REVIEW_STAGE)})
    cand = sorted({r[0] for r in c.execute("select distinct tic from signals where verdict='CANDIDATE'")} - set(rev))
    doc = dict(created_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), review_stage=rev, other_candidate=cand,
               rule="review_stage: reviews.status in " + ",".join(REVIEW_STAGE) + "; other_candidate: any CANDIDATE signal, not review stage")
    s = json.dumps(doc, indent=1); open(out, "w").write(s)
    print(len(rev), "review-stage stars,", len(cand), "other CANDIDATE stars; sha256", hashlib.sha256(s.encode()).hexdigest()[:16])


def old_state(c, tic):
    sig = c.execute("select id, period, verdict, flags from signals where tic=? and kind='periodic' and verdict in ('CANDIDATE','KNOWN')", (tic,)).fetchall()
    rev = dict(c.execute("select signal_id, status from reviews where tic=?", (tic,)).fetchall())
    return [dict(id=a, period=p, verdict=v, flags=f, review=rev.get(a)) for a, p, v, f in sig]


def run(lst, out, shard, nsh, which="review"):
    from vic.config import ROOT
    if str(ROOT).rstrip("/") == "/var/lib/vic": sys.exit("refusing to run against the live data folder")
    from vic.fetch import plan, download_star
    from vic.analyze import prepare, analyze
    from vic import campaign
    from vic.known import load as load_known
    L = json.load(open(lst)); tics = L["review_stage"] + (L["other_candidate"] if which == "all" else [])
    outp = _p.Path(out); done = {json.loads(l)["tic"] for l in open(outp)} if outp.exists() else set()
    c = live(); known = load_known()
    with ThreadPoolExecutor(8) as pool:
        for tic in tics[int(shard)::int(nsh)]:
            if tic in done: continue
            rec = dict(tic=tic, old=old_state(c, tic)); t_ = time.time()
            try:
                row = dict(zip(campaign.COLS, c.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (tic,)).fetchone()))
                lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
                if lc is None: raise RuntimeError("no light curve")
                _, sx, _ = analyze(tic, prepare(lc, row), lc["meta"], row, known.get(tic, []))
                rec["new"] = [dict(period=s["period"], verdict=s["verdict"], flags=s.get("flags"), snr_pink=s.get("snr_pink"),
                                   leo_fa=s.get("leo_fa"), demoted_by=s.get("demoted_by")) for s in sx if s["kind"] == "periodic"]
            except Exception as e:
                rec["error"] = repr(e)[:200]
            rec["seconds"] = round(time.time() - t_, 1)
            with open(outp, "a") as f: f.write(json.dumps(rec, default=float) + "\n")


def match(p, sigs):
    for s in sigs:
        if any(abs(s["period"] / p - k) < 0.002 * k for k in (1, 0.5, 2)): return s
    return None


def report(out):
    R = [json.loads(l) for l in open(out)]; E = [r for r in R if "error" in r]; R = [r for r in R if "error" not in r]
    c = collections.Counter(); newc = 0
    for r in R:
        for o in r["old"]:
            n = match(o["period"], r["new"]); nv = n["verdict"] if n else "not found"
            c[(o["review"] or "no review", o["verdict"], nv)] += 1
        newc += sum(1 for s in r["new"] if s["verdict"] in ("CANDIDATE", "KNOWN") and not match(s["period"], r["old"]))
    print(f"stars {len(R)} (+{len(E)} errors)")
    print("| old review status | old verdict | new verdict (v5.2) | signals |\n|---|---|---|---|")
    for k, v in sorted(c.items(), key=lambda kv: (-kv[1])): print(f"| {k[0]} | {k[1]} | {k[2]} | {v} |")
    print(f"new CANDIDATE/KNOWN signals with no old counterpart: {newc}")


if __name__ == "__main__":
    a = sys.argv
    {"freeze": lambda: freeze(a[2]), "run": lambda: run(a[2], a[3], a[4], a[5], a[6] if len(a) > 6 else "review"),
     "report": lambda: report(a[2])}[a[1]]()
