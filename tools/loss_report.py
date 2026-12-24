"""Trust test A1 loss report: for every known benchmark planet a gate did not keep, the specific cause with its numbers
(vic/loss_cause.py), recomputed with the current code on the gate's trial root. Read-only on the root.

  VIC_ROOT=<trial root> python tools/loss_report.py <gate result .json> [out.md]"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sys, json, collections, re
from concurrent.futures import ThreadPoolExecutor
from vic.config import ROOT, CAND_SNR, CAND_SDE
from vic.db import connect
from vic.fetch import plan, download_star
from vic.analyze import prepare, analyze
from vic import loss_cause, campaign

assert "/var/lib/vic" not in str(ROOT), "never on the live root"
g = json.load(open(sys.argv[1])); lost = g["five"]["known"]["lost"]
bench = [json.loads(l) for l in open(ROOT / "state" / "benchmark.jsonl")]
P = {b["obj"]: (b["tic"], b["P"]) for b in bench if "obj" in b}
c = connect(); rows = []
by_tic = collections.defaultdict(list)
for x in lost: by_tic[P[x["obj"]][0]].append(x["obj"])
with ThreadPoolExecutor(12) as pool:
    for tic, objs in sorted(by_tic.items()):
        r = c.execute(f"SELECT {','.join(campaign.COLS)} FROM targets WHERE tic=?", (tic,)).fetchone()
        row = dict(zip(campaign.COLS, r))
        lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
        dp = prepare(lc, row); rx, sigs, _ = analyze(tic, dp, lc["meta"], row, [])
        for o in objs:
            k = loss_cause.cause(dp, sigs, P[o][1], CAND_SNR, CAND_SDE, rx); kept = k.get("verdict") == "CANDIDATE" and not k.get("alias")
            rows.append(dict(obj=o, tic=tic, P=P[o][1], old=next(x["why"] for x in lost if x["obj"] == o), kept_now=kept, **k))
            print(o, "|", "KEPT NOW" if kept else k["cause"], flush=True)
klass = lambda s: re.sub(r"[0-9.]+", "#", s.split(":")[0].split("(")[0]).strip()
cnt = collections.Counter(klass(r["cause"]) for r in rows if not r["kept_now"])
unexpl = [r for r in rows if not r["kept_now"] and ("rule not identified" in r["cause"] or "peak missed" in r["cause"])]
L = [f"# A1 loss report ({sys.argv[1].split('/')[-1]})", "", f"{len(rows)} losses in that gate; recomputed with the current code.",
     f"Kept now: {sum(r['kept_now'] for r in rows)}. Without a specific cause: {len(unexpl)}.", "", "| Cause class | n |", "|---|---|"]
L += [f"| {k} | {n} |" for k, n in cnt.most_common()]
L += ["", "| Object | TIC | P (d) | Gate said | Cause now |", "|---|---|---|---|---|"]
L += [f"| {r['obj']} | {r['tic']} | {r['P']:.4f} | {r['old']} | {'kept now' if r['kept_now'] else r['cause']} |" for r in rows]
out = sys.argv[2] if len(sys.argv) > 2 else None
if out: open(out, "w").write("\n".join(L) + "\n"); json.dump(rows, open(out.replace(".md", ".json"), "w"), indent=1, default=str)
print("\n".join(L[:12 + len(cnt)]))
