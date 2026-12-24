"""Audit of the production funnel: how many CANDIDATEs reached the review, and how many outbox packages are known TOIs.
Writes state/truth/funnel.json and FUNNEL.md. Reads only; needs no network (uses state/known.csv)."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import collections, json, re, time
from vic.config import STATE
from vic.db import connect
from vic.known import load, alias
c = connect(); known = load(); q = lambda s, *a: c.execute(s, a).fetchall()
def match(tic, P):
    """Catalogued object on this star at this period (alias class ''), or at an alias, or None."""
    hits = [(alias(P, k["period"]), k["toi"]) for k in known.get(tic, [])]
    hits = [h for h in hits if h[0] is not None]
    return min(hits, key=lambda h: h[0] != "") if hits else None
r = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), targets=dict(q("SELECT status, COUNT(*) FROM targets GROUP BY 1")),
         searched=q("SELECT COUNT(*) FROM results")[0][0], signals={f"{k}/{v}": n for k, v, n in q("SELECT kind, verdict, COUNT(*) FROM signals GROUP BY 1,2")},
         reviews=dict(q("SELECT status, COUNT(*) FROM reviews GROUP BY 1")))
cand = q("SELECT s.id, s.tic, s.period, s.snr, r.status FROM signals s LEFT JOIN reviews r ON r.signal_id=s.id WHERE s.verdict='CANDIDATE'")
miss = [x for x in cand if x[4] is None]; done = collections.defaultdict(list)
for _, t, P, _, st in cand:
    if st: done[t].append(P)
dup = sum(any(abs(P / p - 1) < 1e-3 for p in done[t]) for _, t, P, _, _ in miss)
r["candidates"] = dict(total=len(cand), stars=len({x[1] for x in cand}), reviewed=len(cand) - len(miss), same_signal_already_reviewed=dup,
                       never_reviewed=len(miss) - dup, not_reviewed_ids=[x[0] for x in miss])
rej = collections.Counter()
for (why,) in q("SELECT reasons FROM reviews WHERE status='REJECTED'"):
    try: L = json.loads(why)
    except (TypeError, ValueError): L = (why or "").split(";")
    rej.update({re.sub(r"[-+]?\d[\d.]*", "#", str(x).split(":")[0].split("(")[0]).strip()[:60] for x in (L if isinstance(L, list) else [L])})
r["rejection_reasons"] = dict(rej.most_common(15)); pk = []
for p in sorted((STATE.parent / "outbox").glob("*/manifest.json")):
    m = json.load(open(p)); h = match(m["tic"], m["period"])
    pk.append(dict(package=p.parent.name, tic=m["tic"], signal_id=m["signal_id"], period=m["period"], status=m.get("status"),
                   known=h[1] if h and h[0] == "" else None, alias_of=f"{h[0]} {h[1]}" if h and h[0] != "" else None,
                   star_has_known=sorted({k["toi"] for k in known.get(m["tic"], [])})[:4]))
new = [x for x in pk if not x["known"] and not x["alias_of"]]
r["packages"] = dict(total=len(pk), known=sum(bool(x["known"]) for x in pk), alias=sum(bool(x["alias_of"]) for x in pk), new=len(new),
                     new_on_known_host=sum(bool(x["star_has_known"]) for x in new), rows=pk)
r["runs"] = {f"{k}/{s or 'open'}": n for k, s, n in q("SELECT kind, status, COUNT(*) FROM runs GROUP BY 1,2")}
OUT = STATE / "truth"; OUT.mkdir(exist_ok=True); (OUT / "funnel.json").write_text(json.dumps(r, indent=1))
P, K = r["packages"], r["candidates"]
md = [f"# Funnel audit, {r['utc']}", "", "| step | count |", "|---|---|", f"| stars searched | {r['searched']} |", *[f"| signals {k} | {v} |" for k, v in r["signals"].items()],
      f"| CANDIDATEs | {K['total']} on {K['stars']} stars |", f"| reached the review | {K['reviewed']} |", f"| not reviewed: same signal already reviewed | {dup} |",
      f"| not reviewed: never | {K['never_reviewed']} |", *[f"| review {k} | {v} |" for k, v in r["reviews"].items()], f"| outbox packages | {P['total']} |",
      f"| ... of a catalogued object | {P['known']} |", f"| ... at an alias of one | {P['alias']} |", f"| ... new | {P['new']} ({P['new_on_known_host']} on stars with another catalogued object) |",
      "", "## Rejection reasons", "", *[f"- {k}: {v}" for k, v in r["rejection_reasons"].items()], "", "## Packages at a catalogued period", "",
      *[f"- {x['package']}: {x['known'] or x['alias_of']}" for x in pk if x["known"] or x["alias_of"]]]
(OUT / "FUNNEL.md").write_text("\n".join(md) + "\n", encoding="utf-8"); print("\n".join(md))
