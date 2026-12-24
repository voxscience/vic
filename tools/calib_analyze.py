"""Unblinded analysis of a pre-registered calibration (decisions 0058, 0062): written before any grade existed (2026-12-23).

  python tools/calib_analyze.py ROOT SAMPLE.json OUT.md

Reads ROOT/state/vic.db (read-only), ROOT/state/review_stage_snapshot.json (review outcomes frozen before deep checks)
and ROOT/state/evidence/scorecards.json (grades). Refuses to run while any lead still waits for deep checks, or if the grades
are older than the snapshot. Labels come only from SAMPLE.json, joined here and nowhere earlier.

Per object (one per sample row), the stage at which it left the pipeline and the rule that decided it:
  no data -> not found at its period (search) -> found but not CANDIDATE (search verdict and flags) -> review outcome
  (REJECTED with reasons, CAUTION = catalogue rule, SHORTLIST) -> grade (tier and every criterion short of top tier).
Found = a periodic signal within 1% of the catalogue period or of its 1/2 or 2x alias (as truth.match).
Top tier, primary (protocol 0058): every criterion at the top level except K1, and not CAUTION or REJECTED at review.
Variants: also excluding K2; and "without catalogue rules" (CAUTION from the catalogue rule ignored, its later grade used).
Shares carry Wilson 95% intervals."""
import sys, json, sqlite3, pathlib, hashlib, collections, time

CAT_RULE = "very strong giant-size signal that never became a TOI: probably already judged an eclipsing binary"


def wilson(k, n, z=1.96):
    if n == 0: return float("nan"), float("nan")
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return max(0.0, c - h), min(1.0, c + h)


def found_at(P0, P, tol=0.01):
    for n in (1, 0.5, 2):
        if abs(P / (P0 * n) - 1) < tol: return "period" if n == 1 else f"alias x{n}"
    return None


def top(results, skip):
    return bool(results) and all(v == "gold" for k, v in results.items() if k not in skip)


def main(root, sample_file, out):
    root = pathlib.Path(root); S = root / "state"
    snap_f, card_f = S / "review_stage_snapshot.json", S / "evidence" / "scorecards.json"
    c = sqlite3.connect(f"file:{S / 'vic.db'}?mode=ro", uri=True)
    pending = c.execute("select count(*) from reviews where package is not null and deep is null and "
                        "(status in ('SHORTLIST','UPDATE','INCOMPLETE') or (status='CAUTION' and reasons=?))", (CAT_RULE,)).fetchone()[0]
    if pending: sys.exit(f"REFUSED: {pending} leads still wait for deep checks; grades are not final")
    if not snap_f.exists() or not card_f.exists(): sys.exit("REFUSED: review-stage snapshot or scorecards missing")
    if card_f.stat().st_mtime < snap_f.stat().st_mtime: sys.exit("REFUSED: scorecards are older than the review snapshot")
    snap = {r["signal_id"]: r for r in json.load(open(snap_f))}
    cards = {x["signal_id"]: x for x in json.load(open(card_f))["cards"]}
    doc = json.load(open(sample_file)); sample = doc["sample"]
    rows = []
    for x in sample:
        tic, P0 = x["tic"], x["period"]
        st = (c.execute("select status from targets where tic=?", (tic,)).fetchone() or ["missing"])[0]
        r = dict(tic=tic, label=x["label"], toi=x.get("toi"), period=P0, stage=None, rule=None, tier=None, top=False, top_noK2=False,
                 top_nocat=False, other_top=0)
        sigs = c.execute("select id, period, verdict, flags from signals where tic=? and kind='periodic'", (tic,)).fetchall()
        hits = [(s, found_at(P0, s[1])) for s in sigs if found_at(P0, s[1])]
        # other signals on the same star that reach top tier (reported, not part of the primary metric)
        for sid, P, v, fl in sigs:
            if not found_at(P0, P) and sid in cards and top(cards[sid]["results"], {"K1"}): r["other_top"] += 1
        if st in ("NODATA", "missing", "TODO"): r.update(stage="no data", rule=st); rows.append(r); continue
        if not hits: r.update(stage="search", rule="not found at its period or 1/2, 2x alias"); rows.append(r); continue
        # the matched signal that got furthest: graded > reviewed > CANDIDATE > other
        hits.sort(key=lambda h: (h[0][0] in cards, h[0][0] in snap, h[0][2] == "CANDIDATE"), reverse=True)
        (sid, P, v, fl), how = hits[0]; r.update(found_as=how, signal_id=sid)
        if v != "CANDIDATE": r.update(stage="search", rule=f"{v}: {fl or 'no flag'}"); rows.append(r); continue
        rv = snap.get(sid)
        if rv is None: r.update(stage="review", rule="CANDIDATE but never reviewed"); rows.append(r); continue
        cat = rv["status"] == "CAUTION" and rv["reasons"] == CAT_RULE
        if rv["status"] == "REJECTED" or (rv["status"] == "CAUTION" and not cat):
            r.update(stage="review", rule=f"{rv['status']}: {rv['reasons']}"); rows.append(r); continue
        card = cards.get(sid)
        if card is None:
            # Label the deep outcome itself (amended 2026-12-23 after the 0058 result: the earlier label 'no grade (no package or deep
            # check failed)' lumped deep-stage demotions with failures; counts and metrics are unchanged).
            dr = c.execute("select status, deep from reviews where signal_id=?", (sid,)).fetchone()
            dj = json.loads(dr[1]) if dr and dr[1] else {}
            if dr and dr[0] == "DEMOTED":
                why = "; ".join(dj.get("reasons") or []) or "no reason stored"
                kind = ("TRICERATOPS" if "TRICERATOPS" in why else "difference image" if "difference image" in why
                        else "noise floor" if "noise floor" in why else "other")
                rule = f"DEMOTED at deep ({kind}): {why}"
            elif dr and dr[0] == "INCOMPLETE":
                rule = f"INCOMPLETE at deep (failure, not a decision): {str(dj.get('incomplete'))[:90]}"
            else:
                rule = f"no grade: deep status {dr[0] if dr else 'missing'}, no scorecard"
            r.update(stage="deep", rule=rule, caution=cat); rows.append(r); continue
        res = card["results"]; short = [k for k, v_ in res.items() if v_ != "gold" and k != "K1"]
        r.update(stage="graded", tier=card["tier"], caution=cat, rule=("CAUTION at review (catalogue rule); " if cat else "") +
                 ("; ".join(f"{k} {res[k]}" for k in short) or "every criterion at top level (K1 excluded)"),
                 top=(not cat) and top(res, {"K1"}), top_noK2=(not cat) and top(res, {"K1", "K2"}), top_nocat=top(res, {"K1"}))
        rows.append(r)
    labels = list(dict.fromkeys(x["label"] for x in sample))
    sha = hashlib.sha256(open(sample_file, "rb").read()).hexdigest()
    L = [f"# Calibration result: {doc.get('test', 'blind calibration')} (decision {doc.get('decision', '0058')})", "",
         f"Computed {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())} by tools/calib_analyze.py "
         f"(sha256 {hashlib.sha256(open(__file__, 'rb').read()).hexdigest()[:16]}). Sample sha256 {sha}.", "",
         "## Top tier by label", "", "| Label | Objects | Top tier (primary: K1 excluded) | also K2 excluded | without catalogue rules |",
         "|---|---|---|---|---|"]
    for lab in labels:
        R = [r for r in rows if r["label"] == lab]; n = len(R)
        cells = []
        for key in ("top", "top_noK2", "top_nocat"):
            k = sum(r[key] for r in R); lo, hi = wilson(k, n); cells.append(f"{k} ({k / n:.1%}; 95% {lo:.1%}-{hi:.1%})")
        L.append(f"| {lab} | {n} | " + " | ".join(cells) + " |")
    L += ["", "## Where each group left the pipeline", "", "| Label | " + " | ".join(
        ["no data", "search", "review", "deep", "graded, not top", "graded, top (primary)"]) + " |", "|---" * 7 + "|"]
    for lab in labels:
        R = [r for r in rows if r["label"] == lab]; cnt = collections.Counter(
            "graded, top (primary)" if r["top"] else ("graded, not top" if r["stage"] == "graded" else r["stage"]) for r in R)
        L.append(f"| {lab} | " + " | ".join(str(cnt[k]) for k in ["no data", "search", "review", "deep", "graded, not top",
                                                                    "graded, top (primary)"]) + " |")
    L += ["", "## Deciding rule, by label (counts)", ""]
    for lab in labels:
        L += [f"### {lab}", "", "| Stage | Rule | Objects |", "|---|---|---|"]
        cnt = collections.Counter((r["stage"], (r["rule"] or "")[:110]) for r in rows if r["label"] == lab)
        for (stg, rule), k in sorted(cnt.items(), key=lambda kv: -kv[1]): L.append(f"| {stg} | {rule} | {k} |")
        L.append("")
    L += ["## Every object", "", "| TIC | TOI | Label | Period (d) | Stage | Tier | Top (primary) | Rule |", "|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["label"], r["tic"])):
        L.append(f"| {r['tic']} | {r['toi'] or '-'} | {r['label']} | {r['period']:.5f} | {r['stage']} | {r['tier'] or '-'} | "
                 f"{'yes' if r['top'] else 'no'} | {(r['rule'] or '')[:140]} |")
    other = sum(r["other_top"] for r in rows)
    L += ["", f"Signals at other periods on these stars that reach top tier (K1 excluded): {other} (not in the primary metric).", ""]
    pathlib.Path(out).write_text("\n".join(L) + "\n")
    pathlib.Path(out).with_suffix(".json").write_text(json.dumps(rows, indent=1, default=str))
    print("\n".join(L[:14]))


if __name__ == "__main__":
    main(*sys.argv[1:4])
