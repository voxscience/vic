"""Vic dashboard: the public face of the hunt (the old status page moved to /status). Read only: it reads the database,
state files, the scoreboard and the activity log, and never sends, writes or publishes anything."""
import csv, json, math, threading, time
from pathlib import Path
from ..config import CODE, ROOT, STATE, localize
from .platform import OPS

NAME, TAGLINE = "Vic", "An open search for transiting planets in TESS data"
W = OPS.get("web", {})
SCOREBOARD = Path(W.get("scoreboard_dir", "/var/lib/vic/scoreboard"))
RELEASES = CODE.parent if CODE.parent.name == "releases" else Path("/opt/vic/releases")
RANK = {"GOLD": 0, "SILVER": 1, "BRONZE": 2}
STAGE_HELP = {
    "hunt": "Searches TESS light curves for repeating dips (two lanes share the GPU)",
    "web": "Serves this page",
    "truth": "Plants fake planets and scrambles real data to measure what the hunt finds and what it wrongly flags",
    "review": "Second look at every new candidate: size, shape, depth, Gaia star data",
    "deep": "Deep checks on shortlisted leads: TRICERATOPS false-positive test, difference images, ExoFOP lookup",
    "feed": "Keeps the star queue topped up, best stars first",
    "backup": "Nightly copy of the database",
    "daily": "Daily audit and test report",
    "sector_check": "Watches for new TESS sectors",
    "refresh": "Weekly refresh of star parameters",
    "fap": "Per-star false-alarm tests (D3)",
    "star_props": "Gaia star data for every searched star",
    "ffi_diff": "Full-frame difference images: is the dip on the target star?",
    "tiers": "Grades every packaged candidate GOLD / SILVER / BRONZE against the evidence standard",
}
_cache, _lock = {}, threading.Lock()

def _cached(key, ttl, fn):
    with _lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < ttl: return hit[1]
    v = fn()
    with _lock: _cache[key] = (time.time(), v)
    return v

def _json(p):
    try: return json.loads(Path(p).read_text())
    except (OSError, ValueError): return None

def _num(x):
    try:
        v = float(x); return v if math.isfinite(v) else None
    except (TypeError, ValueError): return None

def planets(cards, ffi_tried=frozenset()):
    """Distinct planets, as the scoreboard counts them: packages of one star whose periods agree within 0.1% are one planet,
    graded by its newest FULLY MEASURED package (decision 0046 as amended 2026-12-22: the latest search has the most data, but a
    newer copy still waiting for a measurement that an older copy has does not decide yet). A2 without a 2-minute or a
    full-frame difference image result counts as not measured. cards[0] is the package that decides."""
    groups = []
    for x in cards:
        p = _num(x.get("period")) or 0
        g = next((g for g in groups if g["tic"] == x["tic"] and p and abs(p / g["period"] - 1) < 1e-3), None)
        if g is None: groups.append(dict(tic=x["tic"], period=p, cards=[x]))
        else: g["cards"].append(x)
    def nm(x):
        out = {k for k, v in (x.get("results") or {}).items() if v == "not measured"}
        if (x.get("evidence") or {}).get("diff_sigma") is None and x.get("signal_id") not in ffi_tried: out.add("A2")
        return out
    for g in groups:
        g["cards"].sort(key=lambda x: -int(x.get("signal_id") or 0))
        never = set.intersection(*(nm(x) for x in g["cards"]))
        rep = next(x for x in g["cards"] if nm(x) <= never)
        g["waiting"] = rep is not g["cards"][0]
        g["cards"].remove(rep); g["cards"].insert(0, rep); g["tier"] = rep["tier"]
    return groups

def ffi_tried(c):
    return frozenset(r[0] for r in c.execute("SELECT DISTINCT signal_id FROM ffi_diff WHERE source='signal'"))

def history():
    rows = []
    try:
        with open(SCOREBOARD / "history.csv") as fh: rows = list(csv.DictReader(fh))
    except OSError: pass
    return rows

def _epoch(utc):
    try: return time.mktime(time.strptime(utc, "%Y-%m-%dT%H:%M:%SZ")) - time.timezone
    except (TypeError, ValueError): return None

def tier_series(rows):
    """Last scoreboard row of each UTC day."""
    days = {}
    for r in rows:
        if r.get("utc"): days[r["utc"][:10]] = r
    return [dict(day=d, gold=_num(r.get("gold_d")), silver=_num(r.get("silver_d")), bronze=_num(r.get("bronze_d")),
                 strict_ref=_num(r.get("strict_ref_per_1000")), stars=_num(r.get("stars"))) for d, r in sorted(days.items())]

def deltas(now_counts, rows):
    """Change in distinct planets against the newest scoreboard row at least 24 h old that has them."""
    cut = time.time() - 86400
    old = [r for r in rows if (_epoch(r.get("utc")) or 0) <= cut and _num(r.get("gold_d")) is not None]
    if not old: return {}
    r = old[-1]
    return {t: now_counts[t] - int(_num(r.get(t.lower() + "_d"))) for t in RANK}

def releases():
    out = []
    try: lines = (RELEASES / "history.jsonl").read_text().splitlines()
    except OSError: lines = []
    for l in lines:
        try: h = json.loads(l)
        except ValueError: continue
        d = next(iter(RELEASES.glob(h["sha"][:12] + "*")), None)
        nums = sorted(p.name[:4] for p in (d / "docs" / "decisions").glob("0[0-9][0-9][0-9]*")) if d else []
        out.append(dict(utc=h["utc"], sha=h["sha"][:7], label=nums[-1] if nums else h["sha"][:7]))
    return out

def speed(c):
    """Stars per full hour over the last 7 days (the hour in progress is left out)."""
    hours = c.execute("SELECT substr(utc,1,13), COUNT(*) FROM results WHERE utc > strftime('%Y-%m-%dT%H:%M:%SZ','now','-7 days') "
                      "AND utc < strftime('%Y-%m-%dT%H:00:00Z','now') GROUP BY 1 ORDER BY 1").fetchall()
    return [dict(h=h + ":00Z", n=n) for h, n in hours]

def totals(c):
    days = c.execute("SELECT substr(utc,1,10), COUNT(*) FROM results GROUP BY 1 ORDER BY 1").fetchall()
    run, out = 0, []
    for d, n in days:
        run += n; out.append(dict(day=d, total=run))
    return out

def _other_tois(tic, period):
    try:
        from ..known import load, alias
        known = _cached("known", 3600, load)
    except Exception: return []
    out = []
    for k in known.get(tic, []):
        p = _num(k.get("period"))
        if p and alias(period, p, tol=0.01) is None and "false positive" not in k["toi"]: out.append(dict(toi=k["toi"], period=p))
    return out

def provisional(c, card):
    """Decision 0048: SILVER only on A1 (TRICERATOPS "likely planet"), NFPP at the GOLD level, and no imaging contrast curve
    used. Shown as provisional GOLD with a caveat; never counted as GOLD."""
    e = card.get("evidence") or {}
    if card.get("tier") != "SILVER" or card.get("short_of_gold") != ["A1"] or _num(e.get("nfpp")) is None or _num(e.get("nfpp")) >= 0.001:
        return False
    r = c.execute("SELECT json_extract(deep,'$.contrast_curve') FROM reviews WHERE signal_id=?", (card.get("signal_id"),)).fetchone()
    return not (r and r[0])

def mark_provisional(c, groups):
    for g in groups: g["provisional"] = provisional(c, g["cards"][0])
    return groups

def gold_gallery(c, groups):
    out, now = [], time.time()
    for g in groups:
        if g["tier"] != "GOLD" and not g.get("provisional"): continue
        card = g["cards"][0]
        row = c.execute("SELECT package FROM reviews WHERE signal_id=?", (card["signal_id"],)).fetchone()
        pkg = Path(localize(row[0])) if row and row[0] else None
        fit = _json(pkg / "fit.json") if pkg else None
        fit = fit or {}
        P = _num(fit.get("period")) or _num(card.get("period")); t0 = _num(fit.get("epoch_btjd"))
        nxt = None
        if P and t0 is not None:
            t0_unix = (t0 + 2457000 - 2440587.5) * 86400
            nxt = t0_unix + math.ceil((now - t0_unix) / (P * 86400)) * P * 86400
        others = _other_tois(g["tic"], P) if P else []
        badges = ["possible 2nd planet in a known system"] if others else []
        fpp = _num((card.get("evidence") or {}).get("fpp"))
        if g.get("provisional"): badges.insert(0, f"provisional: FPP {fpp:.3f} > 0.015, no high-res imaging yet" if fpp is not None else "provisional")
        out.append(dict(tic=g["tic"], provisional=bool(g.get("provisional")), rp=_num(card.get("rp")) or _num(fit.get("rp_re")), period=P, next_transit=nxt,
                        dur_h=_num(fit.get("duration_h")), plot=bool(pkg and (pkg / "transit.png").exists()), badges=badges, others=others))
    out.sort(key=lambda x: (x["provisional"], x["next_transit"] or 9e18))
    return out

def plot_path(c, tic):
    """transit.png of a GOLD planet's package; None for anything else (the page serves no other file)."""
    e = _json(STATE / "evidence" / "scorecards.json") or {}
    for g in planets(e.get("cards", []), ffi_tried(c)):
        if g["tic"] == tic and (g["tier"] == "GOLD" or provisional(c, g["cards"][0])):
            row = c.execute("SELECT package FROM reviews WHERE signal_id=?", (g["cards"][0]["signal_id"],)).fetchone()
            p = Path(localize(row[0])) / "transit.png" if row and row[0] else None
            return p if p and p.exists() else None
    return None

def activity(n=30):
    try: lines = (ROOT / "activity.log").read_text(errors="replace").splitlines()
    except OSError: return []
    return [l for l in lines if l.strip()][-n:][::-1]

def health(s, latest):
    jobs = {j["kind"]: j for j in s["jobs"]}
    stages = (latest or {}).get("stages", {})
    out = []
    for k in list(jobs) + [k for k in stages if k not in jobs]:
        j, st = jobs.get(k, {}), stages.get(k, {})
        bad = bool(st.get("red")) or j.get("state") == "failed" and not st
        state = "paused" if j.get("paused") else (j.get("state") or ("late" if st.get("red") else "ok"))
        out.append(dict(stage=k, ok=not bad, state=state, help=STAGE_HELP.get(k, ""), note=st.get("note") or j.get("progress") or j.get("note") or ""))
    return out

def data(c, s):
    e = _json(STATE / "evidence" / "scorecards.json") or {}
    cards = e.get("cards", [])
    groups = mark_provisional(c, planets(cards, ffi_tried(c)))
    counts = {t: sum(g["tier"] == t and not g["provisional"] for g in groups) for t in RANK}
    counts["PROVISIONAL"] = sum(g["provisional"] for g in groups)
    rows = history(); latest = _json(SCOREBOARD / "latest.json") or {}
    last = rows[-1] if rows else {}
    y = latest.get("yield", {}); tg = y.get("targets", {"gold": 10, "stars_h": 5000, "strict_ref": 0.7, "silver_data_gaps": 0})
    ref = ((latest.get("live") or {}).get("strict_split") or {}).get("reference", {})
    # decision 0061: the GOLD-count target is retired; the dashboard tracks the trust standard (0060) instead
    trust = _json(STATE / "trust_status.json") or {}
    goals = [
        dict(key="trust", label="Trust standard tests passing (decision 0060)", value=trust.get("passed"), target=trust.get("total") or 1, kind="up",
             text="Tests and pass marks fixed in advance; production and publishing resume stage by stage as they pass"),
        dict(key="fp_top", label="Known false positives graded top tier (blind calibration)", value=trust.get("calib_fp_top"), target=0, kind="down",
             text="TFOP-confirmed false positives that Vic would have called GOLD with their answers hidden; must be 0"),
        dict(key="lost", label="Known planets lost without a stated cause", value=trust.get("unexplained_losses"), target=0, kind="down",
             text="Benchmark planets the pipeline drops for no measured reason; must be 0"),
        dict(key="speed", label="Stars per hour (24 h average)", value=(latest.get("speed") or {}).get("mean_24h"), target=tg.get("stars_h", 5000), kind="up",
             text="How many stars the hunt searches per hour, averaged over the last day"),
        dict(key="strict", label="Strict yield on the reference list", value=_num(ref.get("per_1000")), target=tg.get("strict_ref", 0.7), kind="hold",
             text="Strong candidates per 1,000 stars on the fixed 2-minute list; must hold at 0.70 or above"),
        dict(key="gaps", label="Packages held back only by missing data", value=_num(last.get("t2_only_missing")), target=tg.get("silver_data_gaps", 0), kind="down",
             text="Candidates that would grade higher if a missing measurement were taken"),
    ]
    return dict(
        frozen=(STATE / "FREEZE").read_text().strip() if (STATE / "FREEZE").exists() else None, trust=trust,
        name=NAME, tagline=TAGLINE, utc=s["utc"], release=s["release"], scored_utc=e.get("utc"), scoreboard_utc=latest.get("utc"),
        criteria=len(e.get("criteria", [])), counts=counts, deltas=deltas({t: counts[t] for t in RANK}, rows), goals=goals,
        tier_history=tier_series(rows), speed=_cached("speed", 300, lambda: speed(c)), totals=_cached("totals", 600, lambda: totals(c)),
        releases=_cached("releases", 600, releases), gold=gold_gallery(c, groups), health=health(s, latest), activity=activity(),
        stars_total=(latest.get("live") or {}).get("stars"))

PAGE = r"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Vic</title><style>
:root{color-scheme:light;--bg:#f4f5f7;--card:#fff;--ink:#191919;--dim:#666;--line:#e3e5e8;--grid:#eceef1;
--s1:#257de0;--s2:#f47230;--s3:#00b894;--good:#0aac23;--bad:#dc3c3d;--warn:#fbb315;--gold:#f47230;--silver:#257de0;--bronze:#00b894;--hero1:#0e3d7e;--hero2:#1b64be}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#111;--card:#191919;--ink:#efefef;--dim:#9c9c9c;--line:#2c2c2c;--grid:#262626;
--s1:#338ced;--s2:#e76624;--s3:#00a888;--gold:#e76624;--silver:#338ced;--bronze:#00a888;--hero1:#0b2245;--hero2:#123c73}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,"Segoe UI",sans-serif}
main{max-width:1180px;margin:0 auto;padding:0 16px 40px}h2{font-size:17px;margin:34px 0 12px}.dim{color:var(--dim)}.num{font-variant-numeric:tabular-nums}
.hero{background:linear-gradient(120deg,var(--hero1),var(--hero2));color:#fff;padding:34px 24px;border-radius:0 0 14px 14px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:20px}
.hero h1{font-size:44px;margin:0;letter-spacing:.5px}.hero p{margin:4px 0 0;opacity:.85;font-size:17px}.big{text-align:right}.big b{font-size:64px;line-height:1;display:block}.big span{opacity:.85}
.grid{display:grid;gap:14px}.g3{grid-template-columns:repeat(auto-fit,minmax(250px,1fr))}.g2{grid-template-columns:repeat(auto-fit,minmax(420px,1fr))}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px}
.tile{border-top:6px solid var(--c)}.tile .n{font-size:46px;font-weight:700;line-height:1.1}.tile h3{margin:0;font-size:15px;letter-spacing:1px}.tile .d{font-size:13px;color:var(--dim)}
.goal{margin:10px 0 16px}.goal .top{display:flex;justify-content:space-between;gap:10px}.bar{height:10px;border-radius:5px;background:var(--grid);overflow:hidden;margin:6px 0 4px}
.bar i{display:block;height:100%;border-radius:5px;background:var(--s1)}.ok{color:var(--good)}.no{color:var(--bad)}
svg{display:block;width:100%;height:auto;overflow:visible}svg text{fill:var(--dim);font-size:11px}.axis{stroke:var(--line)}.gl{stroke:var(--grid)}
.tip{position:fixed;pointer-events:none;background:var(--card);border:1px solid var(--line);border-radius:6px;padding:6px 9px;font-size:13px;box-shadow:0 2px 8px #0003;display:none;z-index:9}
.legend{display:flex;gap:14px;font-size:13px;color:var(--dim);margin-bottom:6px}.legend i{display:inline-block;width:12px;height:3px;border-radius:2px;vertical-align:middle;margin-right:5px}
details{margin-top:8px;font-size:13px}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:4px 8px;border-top:1px solid var(--line)}
.planet img{width:100%;border-radius:6px;border:1px solid var(--line);background:#fff;margin:8px 0}.planet h3{margin:0}.facts{display:flex;gap:16px;flex-wrap:wrap;margin:6px 0}
.earth{display:inline-block;border-radius:50%;background:radial-gradient(circle at 35% 35%,#7cc4ff,#1b64be);vertical-align:middle}
.planet.prov{border:2px dashed var(--line)}.badge{display:inline-block;font-size:12px;border:1px solid var(--line);border-radius:12px;padding:2px 9px;margin:2px 4px 0 0}.cd{font-weight:600}
.dots{display:flex;flex-wrap:wrap;gap:8px}.dot{display:flex;align-items:center;gap:6px;border:1px solid var(--line);border-radius:16px;padding:4px 10px;background:var(--card);font-size:13px;cursor:default}
.dot i{width:10px;height:10px;border-radius:50%;background:var(--good)}.dot.bad i{background:var(--bad)}
.log{font:13px/1.5 ui-monospace,Consolas,monospace;white-space:pre-wrap;word-break:break-word}.log div{padding:3px 6px;border-radius:4px}.log .hl{background:color-mix(in srgb,var(--s2) 14%,transparent)}
footer{margin-top:30px;font-size:12px;color:var(--dim)}
</style></head><body><div class=tip id=tip></div>
<header class=hero><div><h1 id=name>Vic</h1><p id=tagline></p></div><div class=big><b id=trustbig class=num>-</b><span>trust standard tests passing</span></div></header>
<div id=freeze class=card style="display:none;border:2px solid var(--bad);margin:12px 0"></div>
<main>
<h2>Discoveries</h2><div class="grid g3" id=tiles></div>
<h2>Goals for the v4 release</h2><div class=card id=goals></div>
<h2>Improvement over time</h2><div class="grid g2">
<div class=card><b>Planets by grade, by day</b><div id=c_tiers></div></div>
<div class=card><b>Stars searched per hour (last 7 days)</b><div id=c_speed></div></div>
<div class=card><b>Stars searched, running total</b><div id=c_total></div></div>
<div class=card><b>Strict yield per 1,000 stars (reference list)</b><div id=c_yield></div></div></div>
<h2>GOLD planets <span class=dim style="font-size:14px;font-weight:400">(provisional ones last, with their caveat)</span></h2><div class="grid g3" id=gallery></div>
<h2>Pipeline health</h2><div class=dots id=health></div>
<h2>Activity log</h2><div class="card log" id=log></div>
<footer id=foot></footer></main>
<script>
const $=id=>document.getElementById(id), el=(t,a={},...k)=>{const e=document.createElement(t);for(const[x,v]of Object.entries(a))x=="text"?e.textContent=v:e.setAttribute(x,v);k.forEach(c=>e.append(c));return e};
const fmt=n=>n==null?"–":Number(n).toLocaleString("en-US"), tip=$("tip");
function showTip(ev,html){tip.innerHTML="";html.forEach(l=>tip.append(el("div",{text:l})));tip.style.display="block";tip.style.left=Math.min(ev.clientX+14,innerWidth-230)+"px";tip.style.top=(ev.clientY+14)+"px"}
function hideTip(){tip.style.display="none"}
const SENT0={GOLD:n=>`Passed all ${n} checks. Ready for expert follow-up.`,SILVER:()=>"Strong evidence, but at least one check is short of the GOLD level.",BRONZE:()=>"Promising, but a check failed or key data is missing."};
const SENT=SENT0,COL={GOLD:"var(--gold)",SILVER:"var(--silver)",BRONZE:"var(--bronze)"};
function lineChart(box,series,{markers=[],ref=null,yfmt=v=>fmt(Math.round(v*100)/100),xfmt=x=>x,h=220}={}){
  box.innerHTML="";const W=520,H=h,L=52,R=70,T=12,B=26,NS="http://www.w3.org/2000/svg",s=document.createElementNS(NS,"svg");
  s.setAttribute("viewBox",`0 0 ${W} ${H}`);const mk=(t,a)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);return e};
  const xs=[...new Set(series.flatMap(q=>q.pts.filter(p=>p.y!=null).map(p=>p.x)))].sort((a,b)=>a-b);if(!xs.length){box.append(el("p",{class:"dim",text:"No data yet."}));return}
  const ys=series.flatMap(q=>q.pts.map(p=>p.y)).filter(v=>v!=null).concat(ref!=null?[ref]:[]);const top=Math.max(...ys)||1,st=niceStep(top/4);let y0=0,y1=Math.ceil(top*1.05/st)*st;
  const x0=xs[0],x1=xs[xs.length-1]===x0?x0+1:xs[xs.length-1],X=x=>L+(x-x0)/(x1-x0)*(W-L-R),Y=y=>T+(1-(y-y0)/(y1-y0))*(H-T-B);
  for(let v=y0;v<=y1+st/2;v+=st){s.append(mk("line",{x1:L,x2:W-R,y1:Y(v),y2:Y(v),class:"gl"}));const t=mk("text",{x:L-6,y:Y(v)+4,"text-anchor":"end"});t.textContent=yfmt(v);s.append(t)}
  s.append(mk("line",{x1:L,x2:W-R,y1:Y(y0),y2:Y(y0),class:"axis"}));
  (xs.length>2?[x0,(x0+x1)/2,x1]:[x0,x1]).forEach((v,i,a)=>{const t=mk("text",{x:X(v),y:H-6,"text-anchor":a.length>2?["start","middle","end"][i]:["start","end"][i]});t.textContent=xfmt(v);s.append(t)});
  if(ref!=null){s.append(mk("line",{x1:L,x2:W-R,y1:Y(ref),y2:Y(ref),stroke:"var(--dim)","stroke-dasharray":"4 4"}));const t=mk("text",{x:L+4,y:Y(ref)-4});t.textContent=`floor ${ref}`;s.append(t)}
  let lastX=-1e9,lastRow=0;markers.filter((m,i,a)=>m.x>=x0&&m.x<=x1&&(i==0||a[i-1].label!==m.label)).forEach(m=>{s.append(mk("line",{x1:X(m.x),x2:X(m.x),y1:T,y2:H-B,stroke:"var(--dim)","stroke-dasharray":"2 3"}));
    const row=X(m.x)-lastX>34?0:(lastRow+1)%3;const t=mk("text",{x:X(m.x)+3,y:T+10+row*12});t.textContent=m.label;s.append(t);lastX=X(m.x);lastRow=row});
  const ends=[];series.forEach(q=>{const p=q.pts.filter(p=>p.y!=null);if(!p.length)return;s.append(mk("path",{d:p.map((v,i)=>(i?"L":"M")+X(v.x).toFixed(1)+" "+Y(v.y).toFixed(1)).join(""),fill:"none",stroke:q.color,"stroke-width":2,"stroke-linejoin":"round"}));
    if(p.length<40)p.forEach(v=>s.append(mk("circle",{cx:X(v.x),cy:Y(v.y),r:3,fill:q.color,stroke:"var(--card)","stroke-width":2})));
    const e=p[p.length-1];ends.push({x:X(e.x)+6,y:Y(e.y)+4,text:(series.length>1?q.name+" ":"")+yfmt(e.y)})});
  ends.sort((a,b)=>a.y-b.y).forEach((e,i,a)=>{if(i&&e.y-a[i-1].y<13)e.y=a[i-1].y+13});     // end labels never overlap
  ends.forEach(e=>{const t=mk("text",{x:e.x,y:e.y});t.style.fill="var(--ink)";t.textContent=e.text;s.append(t)});
  const cross=mk("line",{y1:T,y2:H-B,stroke:"var(--dim)",visibility:"hidden"});s.append(cross);
  const hit=mk("rect",{x:L,y:T,width:W-L-R,height:H-T-B,fill:"transparent"});s.append(hit);
  hit.addEventListener("mousemove",ev=>{const r=s.getBoundingClientRect(),vx=x0+((ev.clientX-r.left)/r.width*W-L)/(W-L-R)*(x1-x0);
    const x=xs.reduce((a,b)=>Math.abs(b-vx)<Math.abs(a-vx)?b:a);cross.setAttribute("x1",X(x));cross.setAttribute("x2",X(x));cross.setAttribute("visibility","visible");
    showTip(ev,[xfmt(x,true)].concat(series.map(q=>{const p=q.pts.find(p=>p.x===x);return (series.length>1?q.name+": ":"")+(p&&p.y!=null?yfmt(p.y):"–")})))});
  hit.addEventListener("mouseleave",()=>{cross.setAttribute("visibility","hidden");hideTip()});
  if(series.length>1){const lg=el("div",{class:"legend"});series.forEach(q=>{const i=el("i");i.style.background=q.color;lg.append(el("span",{},i,q.name))});box.append(lg)}
  box.append(s);
  const d=el("details",{},el("summary",{text:"Show as table"})),tb=el("table"),hr=el("tr",{},el("th",{text:"When"}));series.forEach(q=>hr.append(el("th",{text:q.name})));tb.append(hr);
  xs.slice(-60).forEach(x=>{const r=el("tr",{},el("td",{text:xfmt(x,true)}));series.forEach(q=>{const p=q.pts.find(p=>p.x===x);r.append(el("td",{class:"num",text:p&&p.y!=null?yfmt(p.y):"–"}))});tb.append(r)});d.append(tb);box.append(d)}
function niceStep(r){const p=Math.pow(10,Math.floor(Math.log10(r||1))),f=r/p;return (f<=1?1:f<=2?2:f<=2.5?2.5:f<=5?5:10)*p}
const day=s=>Date.parse(s+"T00:00:00Z"), dfmt=(x,full)=>new Date(x).toLocaleDateString("en-US",{timeZone:"UTC",month:"short",day:"numeric",...(full?{year:"numeric"}:{})});
const hfmt=(x,full)=>new Date(x).toLocaleString("en-US",full?{month:"short",day:"numeric",hour:"numeric"}:{month:"short",day:"numeric"});
function countdown(t){if(!t)return"unknown";let s=Math.round(t-Date.now()/1000);if(s<0)return"in transit now";const d=Math.floor(s/86400),h=Math.floor(s%86400/3600),m=Math.floor(s%3600/60),x=s%60;return(d?d+"d ":"")+h+"h "+m+"m "+x+"s"}
let gold=[];
function render(D){
  $("name").textContent=D.name;$("tagline").textContent=D.tagline;document.title=D.name+(D.frozen?" – FROZEN":"");$("trustbig").textContent=D.trust&&D.trust.total?D.trust.passed+" / "+D.trust.total:"–";
  const fz=$("freeze");if(D.frozen){fz.style.display="block";fz.textContent="FROZEN: "+D.frozen+" Tiers below are internal screening results, not endorsed candidates."}else fz.style.display="none";
  const tiles=$("tiles");tiles.innerHTML="";["GOLD","SILVER","BRONZE"].forEach(t=>{const dl=D.deltas[t],c=el("div",{class:"card tile"});c.style.setProperty("--c",COL[t]);
    c.append(el("h3",{text:t}),el("div",{class:"n num",text:fmt(D.counts[t])}),el("div",{text:SENT[t](D.criteria)}),el("div",{class:"d",text:dl==null?"no change data yet":(dl>0?"+":"")+dl+" since yesterday"}));
    if(t==="GOLD"&&D.counts.PROVISIONAL)c.append(el("div",{class:"d",text:"+"+D.counts.PROVISIONAL+" provisional GOLD: every check GOLD except the false-positive test, which needs imaging that does not exist yet"}));tiles.append(c)});
  const g=$("goals");g.innerHTML="";D.goals.forEach(q=>{const v=q.value,t=q.target;let pct,ok;
    if(q.kind=="up"){pct=v==null?0:Math.min(100,v/t*100);ok=v!=null&&v>=t}else if(q.kind=="hold"){pct=v==null?0:Math.min(100,v/(t*1.5)*100);ok=v!=null&&v>=t}else{pct=v==null?0:(v<=t?100:Math.max(5,100-v*4));ok=v!=null&&v<=t}
    const val=q.key=="strict"?(v==null?"–":v.toFixed(3)):fmt(v),tt=q.kind=="hold"?`hold ≥ ${t}`:q.kind=="down"?`target ${t}`:`of ${fmt(t)}`,b=el("div",{class:"bar"}),i=el("i");i.style.width=pct+"%";i.style.background=ok?"var(--good)":"var(--s1)";b.append(i);
    g.append(el("div",{class:"goal"},el("div",{class:"top"},el("b",{text:q.label}),el("span",{class:"num"},el("b",{text:val+" "}),el("span",{class:"dim",text:tt+" "}),el("span",{class:ok?"ok":"dim",text:ok?"✓ met":"in progress"}))),b,el("div",{class:"dim",text:q.text})))});
  const th=D.tier_history.map(r=>({x:day(r.day),...r}));
  lineChart($("c_tiers"),["GOLD","SILVER","BRONZE"].map(t=>({name:t,color:COL[t],pts:th.map(r=>({x:r.x,y:r[t.toLowerCase()]}))})),{xfmt:dfmt});
  const rel=D.releases.map(r=>({x:Date.parse(r.utc),label:r.label}));
  lineChart($("c_speed"),[{name:"stars/h",color:"var(--s1)",pts:D.speed.map(r=>({x:Date.parse(r.h.replace(":00Z",":00:00Z")),y:r.n}))}],{markers:rel,xfmt:hfmt});
  lineChart($("c_total"),[{name:"stars",color:"var(--s1)",pts:D.totals.map(r=>({x:day(r.day),y:r.total}))}],{markers:rel,xfmt:dfmt,yfmt:v=>v>=1e6?(v/1e6).toFixed(2)+"M":v>=1e3?Math.round(v/1e3)+"k":fmt(v)});
  lineChart($("c_yield"),[{name:"per 1,000",color:"var(--s1)",pts:th.map(r=>({x:r.x,y:r.strict_ref}))}],{ref:0.7,xfmt:dfmt,yfmt:v=>v.toFixed(2)});
  gold=D.gold;const gal=$("gallery");gal.innerHTML="";if(!gold.length)gal.append(el("p",{class:"dim",text:"No GOLD planets yet."}));
  gold.forEach(p=>{const sz=p.rp?Math.max(10,Math.min(46,10*Math.sqrt(p.rp))):10,e1=el("span",{class:"earth",title:"Earth for scale"}),e2=el("span",{class:"earth",title:"this planet"});
    e1.style.width=e1.style.height="10px";e2.style.width=e2.style.height=sz+"px";
    const c=el("div",{class:"card planet"+(p.provisional?" prov":"")},el("h3",{text:"TIC "+p.tic+(p.provisional?" · provisional":"")}),el("div",{class:"facts"},el("span",{},e1," ",e2," ",el("b",{text:p.rp?p.rp.toFixed(1)+"× Earth":"size unknown"})),el("span",{},el("b",{text:p.period?p.period.toFixed(1)+"-day year":"orbit unknown"}))));
    if(p.plot)c.append(el("img",{src:"/plot/"+p.tic+".png",alt:"Folded transit of TIC "+p.tic,loading:"lazy"}));
    c.append(el("div",{},"Next transit: ",el("span",{class:"cd num","data-t":p.next_transit||"",text:countdown(p.next_transit)}),el("span",{class:"dim",text:p.next_transit?"  ("+new Date(p.next_transit*1000).toLocaleString("en-US",{timeZone:"UTC",weekday:"short",month:"short",day:"numeric",hour:"2-digit",minute:"2-digit",hour12:false})+" UTC)":""})));
    const bd=el("div");p.badges.forEach(b=>bd.append(el("span",{class:"badge",title:p.others.map(o=>o.toi+" at "+o.period.toFixed(2)+" d").join("; "),text:b})));c.append(bd);gal.append(c)});
  const hl=$("health");hl.innerHTML="";D.health.forEach(h=>{const d=el("div",{class:"dot"+(h.ok?"":" bad"),tabindex:0},el("i"),el("span",{text:h.stage+(h.ok?"":" ✗")}));
    d.addEventListener("mousemove",ev=>showTip(ev,[h.stage+": "+(h.ok?"ok":"needs attention")+" ("+h.state+")",h.help,h.note].filter(Boolean)));d.addEventListener("mouseleave",hideTip);hl.append(d)});
  const lg=$("log");lg.innerHTML="";if(!D.activity.length)lg.append(el("div",{class:"dim",text:"No activity logged yet."}));
  D.activity.forEach(l=>lg.append(el("div",{class:/grad|gold|silver|candidate|found|discover/i.test(l)?"hl":"",text:l})));
  $("foot").textContent=`Release ${D.release} · tiers scored ${D.scored_utc||"–"} · scoreboard ${D.scoreboard_utc||"–"} · page ${D.utc} · read only, refreshes every minute`}
async function load(){try{const r=await fetch("/api/dashboard",{cache:"no-store"});if(r.ok)render(await r.json())}catch(e){}}
load();setInterval(load,60000);setInterval(()=>document.querySelectorAll(".cd").forEach(e=>e.textContent=countdown(+e.dataset.t||0)),1000);
</script></body></html>"""
