"""Vic v3 scoreboard: the same numbers every time, next to published surveys.

Read-only on every Vic database. Self-contained on purpose: it does not import vic, so a code change in
Vic cannot move the yardstick. Writes only to its own folder (latest.json, history.jsonl).

  python scoreboard.py            measure and append to history
  python scoreboard.py --dry      measure and print only

Definitions (decision 0011 / 0014):
  sensitivity  share of injected planets with expected SNR >= 9 recovered as CANDIDATE at the right period
  strong       the same for expected SNR >= 30
  false alarms CANDIDATEs per 1,000 scrambled light curves
  vetted       real periodic signals, SNR >= 9, SDE >= 10, no flag, one per star and period; known non-planets, and new
               signals REJECTED by the review or DEMOTED by the deep checks, are left out
  reliability  1 - (false alarms per scrambled copy x stars searched) / vetted; a lower bound, because the review that
               removes some false alarms runs after the scrambled copies are counted. Not corrected for eclipsing binaries.
"""
import glob, json, math, os, sqlite3, sys, time

ROOT = "/var/lib/vic"; TRIAL = "/var/lib/vic-trial/state/gate"; OUT = os.environ.get("SCOREBOARD_DIR", "/var/lib/vic/scoreboard")   # outputs (data), not the code folder
def prod(commit): return f"run_id IN (SELECT run_id FROM runs WHERE kind='truth' AND dev=0 AND commit_sha='{commit}')"
COMMIT = os.path.basename(os.path.realpath("/opt/vic/current"))   # only test copies searched by the release that is live now
PROD = prod(COMMIT); BASE = "run_id IN (SELECT run_id FROM runs WHERE kind='truth' AND dev=0 AND started_utc<'2026-12-16T03:55')"   # BASE: every v3 release up to 7bc3c50 searched with the same rules
BATCH2 = "2026-12-15T21:20:00Z"          # limits for batch 2 were written before this time (decision 0013)
BATCH3 = "2026-12-16T03:55:00Z"          # batch 3 (scrambles only, started by R Carter's request): measures the false-alarm rate, has no pass limit

def ro(p):
    c = sqlite3.connect(f"file:{p}?mode=ro", uri=True, timeout=60); c.execute("PRAGMA query_only=1"); return c
def wilson(k, n, z=1.96):
    if not n: return [None, None, None]
    p = k / n; d = 1 + z * z / n; m = (p + z * z / (2 * n)) / d; w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [p, max(0.0, m - w), min(1.0, m + w)]
def poisson95(k):
    from scipy.stats import chi2
    return (float(chi2.ppf(.025, 2 * k) / 2) if k else 0.0, float(chi2.ppf(.975, 2 * k + 2) / 2))

def vetted(c):
    rev = dict(c.execute("SELECT signal_id, status FROM reviews")); out, seen = [], {}
    q = ("SELECT id, tic, period, snr, known, verdict FROM signals WHERE kind='periodic' AND verdict IN ('CANDIDATE','KNOWN') "
         "AND snr>=9 AND sde>=10 AND coalesce(flags,'')='' ORDER BY id DESC")
    for i, tic, P, snr, known, v in c.execute(q):
        if any(abs(P / p - 1) < 1e-3 for p in seen.get(tic, ())): continue
        seen.setdefault(tic, []).append(P)
        if v == "KNOWN":
            if "known false positive" not in (known or ""): out.append((tic, "known", None))
        elif rev.get(i) not in ("REJECTED", "DEMOTED"): out.append((tic, "new", rev.get(i) or "not reviewed"))
    return out

def live():
    c = ro(f"{ROOT}/state/vic.db"); r = {}
    r["stars"] = c.execute("SELECT COUNT(*) FROM results").fetchone()[0]
    inj = c.execute(f"SELECT exp_snr, outcome FROM injections WHERE dist='leo' AND exp_snr IS NOT NULL AND {PROD}").fetchall()
    for name, lim in (("sensitivity", 9), ("strong", 30)):
        s = [o for x, o in inj if x >= lim]; k = s.count("recovered"); r[name] = dict(k=k, n=len(s), value=wilson(k, len(s)))
    lost = {}
    for x, o in inj:
        if x >= 9 and o != "recovered": lost[o] = lost.get(o, 0) + 1
    r["lost_all"] = lost; r["lost"] = dict(sorted(lost.items(), key=lambda t: -t[1])[:8])
    for m in ("scramble", "invert"):
        n = c.execute(f"SELECT COUNT(*) FROM truth_copies WHERE method=? AND {PROD}", (m,)).fetchone()[0]
        e = c.execute(f"SELECT tic, snr FROM tces WHERE source=? AND verdict='CANDIDATE' AND {PROD}", (m,)).fetchall(); lo, hi = poisson95(len(e))
        r[m] = dict(copies=n, escapes=len(e), stars=len({t for t, _ in e}), per_1000=1000 * len(e) / n if n else None, lo=1000 * lo / n if n else None, hi=1000 * hi / n if n else None)
    v = vetted(c); n = len(v); known = sum(x[1] == "known" for x in v); st = {}
    for x in v:
        if x[1] == "new": st[x[2]] = st.get(x[2], 0) + 1
    per = lambda x: 1000 * x / r["stars"]; fa = [(r["scramble"][q] or 0) / 1000 * r["stars"] for q in ("per_1000", "lo", "hi")]
    r["vetted"] = dict(total=n, known=known, new=n - known, per_1000=per(n), known_per_1000=per(known), new_per_1000=per(n - known), new_by_review=st)
    r["reliability"] = dict(expected_false=fa, value=[max(0.0, 1 - fa[0] / n), max(0.0, 1 - fa[2] / n), max(0.0, 1 - fa[1] / n)], clean_per_1000=per(max(0.0, n - fa[0])))
    held = sum(json.load(open(m))["status"] == "DO_NOT_SEND" for m in glob.glob(f"{ROOT}/outbox/*/manifest.json"))
    deep = sum(st.get(x, 0) for x in ("STRONG", "OUTBOX", "CHECK_PRIOR")) - held          # new signals that survived every deep check, less the held leads
    r["strict"] = dict(known=known, new=deep, held=held, waiting=sum(st.get(x, 0) for x in ("SHORTLIST", "CAUTION", "UPDATE", "INCOMPLETE", "not reviewed")), per_1000=per(known + deep), new_per_1000=per(deep))
    # strict yield split by star sample (decision 0041): the fixed 2-minute reference list, and the full-frame stars from the feeder,
    # so that searching fainter stars does not read as a worse method. Held outbox leads are not subtracted here (no star link).
    import pandas as pd
    ref = set(pd.read_parquet(f"{ROOT}/state/twomin_targets.parquet").TICID); done = [t for (t,) in c.execute("SELECT tic FROM results")]
    good = ("STRONG", "OUTBOX", "CHECK_PRIOR"); sp = {}
    for name, inside in (("reference", True), ("feeder", False)):
        n = sum((t in ref) == inside for t in done); k = sum((x[0] in ref) == inside and (x[1] == "known" or x[2] in good) for x in v)
        sp[name] = dict(stars=n, strict=k, per_1000=1000 * k / n if n else None)
    r["strict_split"] = sp
    r["candidates"] = dict(c.execute("SELECT verdict, COUNT(*) FROM signals WHERE kind='periodic' GROUP BY 1").fetchall())
    r["reviews"] = dict(c.execute("SELECT status, COUNT(*) FROM reviews GROUP BY 1").fetchall())
    p = f"{ROOT}/state/evidence/scorecards.json"; d = json.load(open(p)); t = [x["tier"] for x in d["cards"].values()] if isinstance(d["cards"], dict) else [x["tier"] for x in d["cards"]]
    r["tiers"] = {k: t.count(k) for k in ("GOLD", "SILVER", "BRONZE")}; r["tiers_utc"] = d.get("utc")
    # T1 counts distinct planets: one star and period packaged twice (a re-detection) is one planet
    cards = d["cards"].values() if isinstance(d["cards"], dict) else d["cards"]; grp = {}
    for x in cards:
        key = next((k for k in grp if k[0] == x["tic"] and abs(k[1] / x["period"] - 1) < 1e-3), (x["tic"], x["period"]))
        grp.setdefault(key, []).append(x)
    # graded by its NEWEST FULLY MEASURED package (decision 0046 as amended 2026-12-22): data only accumulate, so the newest search
    # decides, but a newer copy still waiting for a measurement (not measured where an older copy was) does not decide yet.
    tried = {sid for (sid,) in c.execute("SELECT DISTINCT signal_id FROM ffi_diff WHERE source='signal'")}
    # A2 with neither a 2-min nor a full-frame difference image result is a missing measurement, whatever grade it shows
    # S4 graded below GOLD only because the star is not yet checked in Gaia (0050, rstar_known false) is also a missing measurement
    nm = lambda x: {k for k, v in x["results"].items() if v == "not measured"} | (
        {"A2"} if x["evidence"].get("diff_sigma") is None and x["signal_id"] not in tried else set()) | (
        {"S4"} if not x["evidence"].get("rstar_known") and x["results"].get("S4") not in ("gold", "FAIL") else set())
    uniq, r["awaiting_measurement"] = {}, []
    for key, xs in grp.items():
        xs.sort(key=lambda x: -x["signal_id"]); never = set.intersection(*(nm(x) for x in xs))
        # a newer copy that FAILS a measured check decides at once: more data cannot turn a measured failure into GOLD here
        rep = xs[0] if "FAIL" in xs[0]["results"].values() else next(x for x in xs if nm(x) <= never)
        if rep is not xs[0]: r["awaiting_measurement"].append((xs[0]["tic"], xs[0]["signal_id"], sorted(nm(xs[0]) - never)))
        uniq[key] = (rep["signal_id"], rep["tier"], rep)
    # decision 0048: provisional GOLD = newest package SILVER only on A1 (TRICERATOPS "likely planet"), NFPP at the GOLD level,
    # and no high-resolution imaging used (none public). Shown with a caveat, counted apart from GOLD, never as GOLD.
    cc = {sid: v for sid, v in c.execute("SELECT signal_id, json_extract(deep,'$.contrast_curve') FROM reviews WHERE deep IS NOT NULL")}
    def prov(x): return x["tier"] == "SILVER" and x["short_of_gold"] == ["A1"] and (x["evidence"].get("nfpp") is not None and x["evidence"]["nfpp"] < 0.001) and not cc.get(x["signal_id"])
    tiers = ["PROVISIONAL" if prov(v[2]) else v[1] for v in uniq.values()]
    r["tiers_unique"] = {k: tiers.count(k) for k in ("GOLD", "PROVISIONAL", "SILVER", "BRONZE")}
    r["gold_list"] = sorted(v[2]["tic"] for v in uniq.values() if v[1] == "GOLD")
    r["provisional"] = sorted((v[2]["tic"], v[2]["signal_id"], round(v[2]["period"], 4), v[2]["evidence"]["fpp"], v[2]["evidence"]["nfpp"]) for v in uniq.values() if prov(v[2]))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gaps; g = gaps.summary(); r["data_gaps"] = dict(only_missing=len(g["only_missing"]), no_fail=g["no_fail"], missing=g["missing"])
    return r

def keep(rule, snr, pink, sde):
    pink = pink or 0
    return (pink > 9 and sde >= 8) or pink > 30 if rule == "A" else (snr >= 9 and sde >= 10) or pink > 30

def batch(after=None, before=None):
    """Trial rules against the live rules on the very same copies."""
    t, l = ro(f"{TRIAL}/independent.db"), ro(f"{ROOT}/state/vic.db")
    q = "SELECT tic FROM truth_copies WHERE method='star'"; a = []
    if after: q += " AND utc>=?"; a.append(after)
    if before: q += " AND utc<?"; a.append(before)
    stars = {r[0] for r in t.execute(q, a)}; r = dict(stars=len(stars))
    li = {(x[0], x[1]): x[2:] for x in l.execute(f"SELECT tic, k, outcome, exp_snr, period FROM injections WHERE dist='leo' AND {BASE}")}
    ti = {(x[1], x[2]): (x[0], *x[3:]) for x in t.execute("SELECT id, tic, k, outcome, exp_snr, period FROM injections WHERE dist='leo'") if x[1] in stars}
    both = [k for k in ti if k in li and li[k][1] is not None and abs(li[k][2] / ti[k][3] - 1) < 1e-9 and li[k][1] >= 9]
    r["injections"] = len(both); sig = {}
    for i, s, p, z, f, o in t.execute("SELECT t.injection_id, t.snr, t.snr_pink, t.sde, t.flags, i.outcome FROM tces t JOIN injections i ON i.id=t.injection_id WHERE t.is_injection=1"):
        if not (f or "") and o in ("recovered", "below_threshold"): sig.setdefault(i, []).append((s, p, z))
    livek = {k for k in both if li[k][0] == "recovered"}; r["live_recovered"] = len(livek)
    lc = {(x[0], x[1]): x[2] or 0 for x in l.execute(f"SELECT tic, k, n_candidate FROM truth_copies WHERE method='scramble' AND {BASE}")}
    tc = {(x[0], x[1]): x[2] or 0 for x in t.execute("SELECT tic, k, n_candidate FROM truth_copies WHERE method='scramble'") if x[0] in stars}
    sh = set(lc) & set(tc); r["scrambles"] = len(sh); r["live_escapes"] = sum(lc[x] for x in sh); r["stored_A_escapes"] = sum(tc[x] for x in sh); r["limit"] = r["live_escapes"] + 2 * math.sqrt(max(r["live_escapes"], 1))
    nul = [((x[0], x[1]), x[2:]) for x in t.execute("SELECT tic, k, snr, snr_pink, sde FROM tces WHERE source='scramble' AND coalesce(flags,'')=''") if (x[0], x[1]) in sh]
    r["stored_A_recovered"] = sum(ti[k][1] == "recovered" for k in both)
    for rule in "AB":
        got = {k for k in both if any(keep(rule, *s) for s in sig.get(ti[k][0], ()))}; e = [x for x in nul if keep(rule, *x[1])]
        r[rule] = dict(recovered=len(got), gained=len(got - livek), lost=len(livek - got), escapes=len(e), escape_stars=len({x[0][0] for x in e}), passed=bool(len(got) > len(livek) and len(e) <= r["limit"]))
    return r

def nulls():
    """False alarms of each rule on every scrambled copy of the trial so far (all batches). 'live' is the live rule on the same signals."""
    t = ro(f"{TRIAL}/independent.db"); m = t.execute("SELECT COUNT(*) FROM truth_copies WHERE method='scramble'").fetchone()[0]; out = dict(copies=m)
    sig = t.execute("SELECT tic, k, snr, snr_pink, sde FROM tces WHERE source='scramble' AND coalesce(flags,'')=''").fetchall()
    for name, f in (("live", lambda s, p, z: s >= 9 and z >= 10), ("A", lambda s, p, z: keep("A", s, p, z)), ("B", lambda s, p, z: keep("B", s, p, z))):
        e = {x[:2] for x in sig if f(*x[2:])}; lo, hi = poisson95(len(e)); out[name] = dict(escapes=len(e), per_1000=1000 * len(e) / m, lo=1000 * lo / m, hi=1000 * hi / m)
    return out

def gates():
    """Fixed test: 500 injections, 488 scrambles, 100 inverted copies and 210 known TOIs on the same stars every time."""
    out = []
    for p in sorted(set(glob.glob(f"{ROOT}/state/gate/2*.json") + glob.glob(f"{TRIAL}/2*.json")), key=os.path.basename):
        try: d = json.load(open(p))
        except ValueError: continue
        out.append((os.path.basename(p)[:-5], d))
    return dict(out)

# Targets, decision 0041 (2026-12-20): reach by the v4 release. Never met by loosening decision 0008.
T = dict(gold=10, stars_h=5000, strict_ref=0.70, strict_long=1.0, silver_data_gaps=0)
DAY = 86400
# stage -> (how it is judged, red after this many seconds). 'progress': a long-running worker, judged by its heartbeat and its
# output, because its runs end as aborted at every restart. 'done': last job that ended done. 'data': newest row of a table.
STAGES = dict(hunt=("progress", 3600), web=("progress", 900), truth=("done", DAY), review=("done", DAY), deep=("done", DAY),
              feed=("done", DAY), backup=("done", DAY + 2 * 3600), daily=("done", DAY + 3600), sector_check=("done", DAY),
              refresh=("done", 8 * DAY),                # weekly by design (refresh_days = 7); red only when a week is missed
              fap=("data", DAY), star_props=("data", 7 * DAY), ffi_diff=("data", DAY), tiers=("data", DAY))
DATA = dict(fap="SELECT MAX(started_utc), COUNT(*) FROM runs WHERE kind='fap' AND status='ok'",
            star_props=None, ffi_diff="SELECT MAX(utc), COUNT(*) FROM ffi_diff")

def ts(s):
    import calendar
    return calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")) if s else None
def stages():
    """Last success per stage; red when older than its limit (or never)."""
    c = ro(f"{ROOT}/state/vic.db"); now = time.time(); out = {}
    cols = [x[1] for x in c.execute("PRAGMA table_info(star_props)")]
    for k, (how, lim) in STAGES.items():
        last, note = None, ""
        if how == "progress":
            r = c.execute("SELECT heartbeat, progress FROM jobs WHERE kind=? AND state='leased' ORDER BY id DESC LIMIT 1", (k,)).fetchone()
            last, note = (r[0], r[1] or "") if r else (None, "not running")
            if k == "hunt":
                newest = ts(c.execute("SELECT MAX(utc) FROM results").fetchone()[0])
                last = min(x for x in (last, newest) if x) if last and newest else None
                bad = c.execute("SELECT COUNT(*) FROM jobs WHERE kind='hunt' AND state='failed' AND ended>?", (now - DAY,)).fetchone()[0]
                note += f"; {bad} hunt runs failed in 24 h" if bad else ""
        elif how == "done":
            last = c.execute("SELECT MAX(ended) FROM jobs WHERE kind=? AND state='done'", (k,)).fetchone()[0]
            bad = c.execute("SELECT COUNT(*) FROM jobs WHERE kind=? AND state='failed' AND ended>?", (k, now - DAY)).fetchone()[0]
            note = f"{bad} failed in 24 h" if bad else ""
        else:
            if k == "tiers":
                d = json.load(open(f"{ROOT}/state/evidence/scorecards.json")); last = ts(d.get("utc")); n = len(d["cards"])
            elif k == "star_props":
                n = c.execute("SELECT COUNT(*) FROM star_props").fetchone()[0]
                t = next((x for x in ("utc", "updated_utc", "fetched_utc") if x in cols), None)
                last = ts(c.execute(f"SELECT MAX({t}) FROM star_props").fetchone()[0]) if t and n else None
            else:
                s, n = c.execute(DATA[k]).fetchone(); last = ts(s)
            note = f"{n} rows"
        age = now - last if last else None
        out[k] = dict(last_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(last)) if last else None,
                      age_h=round(age / 3600, 1) if age is not None else None, limit_h=round(lim / 3600, 1),
                      red=age is None or age > lim, note=note)
    return out

def speed():
    c = ro(f"{ROOT}/state/vic.db"); f = "%Y-%m-%dT%H:00:00Z"; now = time.time()
    hour = time.strftime(f, time.gmtime(now)); prev = time.strftime(f, time.gmtime(now - 3600))
    q = "SELECT COUNT(*) FROM results WHERE utc>=? AND utc<?"
    return dict(last_full_hour=c.execute(q, (prev, hour)).fetchone()[0], last_full_hour_utc=prev,
                mean_24h=round(c.execute(q, (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - DAY)), "9")).fetchone()[0] / 24))

def board(R):
    """Short text view: stages, yield against the goal, speed."""
    l, s = R["live"], R["stages"]; red = [k for k, v in s.items() if v["red"]]
    lines = [f"Vic scoreboard {R['utc']}  release {R['release']}  {'ALL GREEN' if not red else 'RED: ' + ', '.join(red)}", ""]
    for k, v in s.items():
        age = "never" if v["age_h"] is None else f"{v['age_h']:>6} h ago"
        lines.append(f"  {'RED  ' if v['red'] else 'ok   '}{k:<13}{age:<14}(limit {v['limit_h']} h)  {v['note']}")
    y, sp = R["yield"], R["speed"]
    lines += ["", f"  Tiers (scored {l['tiers_utc']}): packages GOLD {l['tiers']['GOLD']}, SILVER {l['tiers']['SILVER']}, BRONZE {l['tiers']['BRONZE']}; distinct planets GOLD {l['tiers_unique']['GOLD']}, provisional GOLD {l['tiers_unique'].get('PROVISIONAL', 0)} (0048, caveat: no imaging), SILVER {l['tiers_unique']['SILVER']}, BRONZE {l['tiers_unique']['BRONZE']}",
              f"  Held back only by missing data (T2, target 0): {l['data_gaps']['only_missing']} packages; missing by criterion {l['data_gaps']['missing']}",
              f"  Targets (decision 0041, by v4 release): GOLD {y['gold']} of {T['gold']} (+{l['tiers_unique'].get('PROVISIONAL', 0)} provisional) | stars/h 24 h {R['speed']['mean_24h']:,} of {T['stars_h']:,} | "
              f"strict per 1,000 on the reference sample {l['strict_split']['reference']['per_1000']:.3f} (hold >= {T['strict_ref']}; long-term {T['strict_long']})",
              f"  Strict per 1,000: all {l['strict']['per_1000']:.3f}; reference {l['strict_split']['reference']['stars']:,} stars {l['strict_split']['reference']['per_1000']:.3f}; "
              f"feeder {l['strict_split']['feeder']['stars']:,} stars {l['strict_split']['feeder']['per_1000']:.3f}. GOLD per 1,000 {y['gold_per_1000']:.4f}",
              f"  Stars searched {l['stars']:,}; last full hour ({sp['last_full_hour_utc'][11:13]}Z) {sp['last_full_hour']:,}; 24 h mean {sp['mean_24h']:,}/h"]
    return "\n".join(lines)

GROUPS = (("lost_score", "below_threshold"), ("lost_undetected", "no_detection"), ("lost_transits_cut", "masked_out"), ("lost_few_transits", "too-few-transits"), ("lost_alias", "alias:"))
def row(R):
    """One flat line per measurement, for the dashboard (history.csv)."""
    l = R["live"]; s, g, f, y = l["sensitivity"], l["strong"], l["scramble"], l["reliability"]["value"]
    d = dict(utc=R["utc"], release=R["release"], stars=l["stars"], sens=s["value"][0], sens_lo=s["value"][1], sens_hi=s["value"][2], sens_n=s["n"], strong=g["value"][0], strong_lo=g["value"][1], strong_hi=g["value"][2], strong_n=g["n"],
             false_per_1000=f["per_1000"], false_lo=f["lo"], false_hi=f["hi"], false_n=f["escapes"], scrambles=f["copies"], expected_false=l["reliability"]["expected_false"][0], reliability=y[0], reliability_lo=y[1], reliability_hi=y[2],
             loose=l["vetted"]["total"], loose_per_1000=l["vetted"]["per_1000"], strict=l["strict"]["known"] + l["strict"]["new"], strict_per_1000=l["strict"]["per_1000"], strict_new=l["strict"]["new"], known=l["strict"]["known"], waiting=l["strict"]["waiting"],
             gold=l["tiers"]["GOLD"], silver=l["tiers"]["SILVER"], bronze=l["tiers"]["BRONZE"],
             gold_d=(l.get("tiers_unique") or {}).get("GOLD"), silver_d=(l.get("tiers_unique") or {}).get("SILVER"), bronze_d=(l.get("tiers_unique") or {}).get("BRONZE"), prov_d=(l.get("tiers_unique") or {}).get("PROVISIONAL"))
    left = dict(l["lost_all"])
    for name, key in GROUPS:
        hit = [k for k in left if key in k]; d[name] = sum(left.pop(k) for k in hit)
    d["lost_other"] = sum(left.values())
    st = R.get("stages") or {}
    d.update(t2_only_missing=(l.get("data_gaps") or {}).get("only_missing"), strict_ref_per_1000=((l.get("strict_split") or {}).get("reference") or {}).get("per_1000"), gold_per_1000=(R.get("yield") or {}).get("gold_per_1000"), stars_h_last=(R.get("speed") or {}).get("last_full_hour"),
             stars_h_24h=(R.get("speed") or {}).get("mean_24h"), stages_red=" ".join(k for k, v in st.items() if v["red"]) if st else None)
    return d

if __name__ == "__main__":
    R = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), release=os.path.basename(os.path.realpath("/opt/vic/current"))[:7], live=live())
    R["batch1"], R["batch2"] = batch(before=BATCH2), batch(after=BATCH2, before=BATCH3)
    R["false_alarms"] = nulls()
    R["stages"], R["speed"] = stages(), speed()
    R["yield"] = dict(targets=T, gold=R["live"]["tiers_unique"]["GOLD"], gold_per_1000=1000 * R["live"]["tiers_unique"]["GOLD"] / R["live"]["stars"])
    if "--gates" in sys.argv:
        g = gates(); print({k: {a: (b if not isinstance(b, (dict, list)) else "...") for a, b in v.items()} for k, v in list(g.items())[-3:]}); sys.exit()
    if "--json" in sys.argv: print(json.dumps(R, indent=1))
    print(board(R))
    if "--latest-only" in sys.argv:   # 5-minute dashboard refresh: replace latest.json atomically, no history row
        tmp = f"{OUT}/latest.json.tmp"; json.dump(R, open(tmp, "w"), indent=1); os.replace(tmp, f"{OUT}/latest.json"); sys.exit()
    if "--dry" not in sys.argv:
        tmp = f"{OUT}/latest.json.tmp"; json.dump(R, open(tmp, "w"), indent=1); os.replace(tmp, f"{OUT}/latest.json")
        with open(f"{OUT}/history.jsonl", "a") as f: f.write(json.dumps(R) + "\n")
        import csv
        rows = [row(json.loads(x)) for x in open(f"{OUT}/history.jsonl") if x.strip()]
        with open(f"{OUT}/history.csv", "w", newline="") as f:
            w = csv.DictWriter(f, list(rows[-1])); w.writeheader(); w.writerows({k: (round(v, 5) if isinstance(v, float) else v) for k, v in x.items()} for x in rows)
