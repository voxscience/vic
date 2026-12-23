"""The measured numbers of decision 0011, computed the same way everywhere: completeness C by expected SNR, escapes
(CANDIDATEs per 1,000 null copies) by detected SNR, the VETTED tier, and its false-alarm reliability R_FA by SNR bin."""
import math
from .config import CAND_SNR, CAND_SDE

BINS = (0, 5, 7, 8, 9, 10, 12, 15, 20, 30, 100, math.inf)
def label(lo, hi): return f"{lo:g}-{hi:g}" if math.isfinite(hi) else f">{lo:g}"
def index(x):
    x = max(x, 0.0)          # noise can make the expected SNR of a hardly visible injection slightly negative
    for i in range(len(BINS) - 1):
        if BINS[i] <= x < BINS[i + 1]: return i
    return None
LABELS = [label(BINS[i], BINS[i + 1]) for i in range(len(BINS) - 1)]
PROD = "run_id IN (SELECT run_id FROM runs WHERE kind='truth' AND dev=0)"          # campaign results that count

def wilson(k, n, z=1.0):
    if not n: return None, None, None
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - w), min(1.0, c + w)

def completeness(c, where=PROD, args=()):
    """C = share of injections recovered as CANDIDATE at the exact period, by the SNR expected from the injected model."""
    n, k, det = ([0] * len(LABELS) for _ in range(3))
    for s, o, rec in c.execute(f"SELECT exp_snr, outcome, recovered FROM injections WHERE dist='leo' AND exp_snr IS NOT NULL AND {where}", args):
        i = index(s); n[i] += 1; k[i] += o == "recovered"; det[i] += bool(rec)
    return [dict(snr=LABELS[i], injected=n[i], detected=det[i], recovered=k[i], **dict(zip(("C", "lo", "hi"), wilson(k[i], n[i])))) for i in range(len(n))]

def outcomes(c, where=PROD, args=()):
    return dict(c.execute(f"SELECT outcome, COUNT(*) FROM injections WHERE dist='leo' AND {where} GROUP BY 1 ORDER BY 2 DESC", args).fetchall())

def escapes(c, method, where=PROD, args=()):
    """CANDIDATEs per 1,000 null copies, by detected SNR."""
    n = c.execute(f"SELECT COUNT(*) FROM truth_copies WHERE method=? AND {where}", (method, *args)).fetchone()[0]
    k, t = [0] * len(LABELS), [0] * len(LABELS)
    for s, v in c.execute(f"SELECT snr, verdict FROM tces WHERE source=? AND snr IS NOT NULL AND {where}", (method, *args)):
        i = index(s); t[i] += 1; k[i] += v == "CANDIDATE"
    return dict(copies=n, bins=[dict(snr=LABELS[i], tces=t[i], candidates=k[i], per_1000=1000 * k[i] / n if n else None) for i in range(len(k))],
                total_per_1000=1000 * sum(k) / n if n else None)

NOT_PLANET = "known false positive"
def vetted(c):
    """VETTED tier: real periodic signals that pass every automatic test. One row per star and period (latest search wins).
    New signals must also not be rejected by the review or demoted by the deep checks. Rows carry cls = known | new."""
    rev = dict(c.execute("SELECT signal_id, status FROM reviews").fetchall()); out, seen = [], {}
    q = ("SELECT id, tic, period, snr, known, verdict FROM signals WHERE kind='periodic' AND verdict IN ('CANDIDATE','KNOWN') "
         "AND snr>=? AND sde>=? AND coalesce(flags,'')='' ORDER BY id DESC")
    for i, tic, P, snr, known, v in c.execute(q, (CAND_SNR, CAND_SDE)):
        if any(abs(P / p - 1) < 1e-3 for p in seen.get(tic, ())): continue
        seen.setdefault(tic, []).append(P)
        if v == "KNOWN":
            if NOT_PLANET not in (known or ""): out.append(dict(signal_id=i, tic=tic, period=P, snr=snr, cls="known", review=None))
        elif rev.get(i) not in ("REJECTED", "DEMOTED"):
            out.append(dict(signal_id=i, tic=tic, period=P, snr=snr, cls="new", review=rev.get(i) or "not reviewed"))
    return out

def reliability(rows, esc, searched):
    """R_FA by SNR bin = 1 - expected false alarms / VETTED signals; false alarms = escape rate x stars searched.
    Escapes are measured before the second-pass review, so R_FA is a lower bound. None: no null copies or no signals.
    R_FA_lo uses a 1-sigma upper limit on the escapes (1.84 events when none were seen)."""
    out = []
    for i, b in enumerate(esc["bins"]):
        r = [x for x in rows if index(x["snr"]) == i]; n, k, m = len(r), b["candidates"], esc["copies"]
        fa = k / m * searched if m else None; ul = max(k + math.sqrt(k), 1.84) / m * searched if m else None
        out.append(dict(snr=b["snr"], known=sum(x["cls"] == "known" for x in r), new=sum(x["cls"] == "new" for x in r), expected_false=fa,
                        R_FA=max(0.0, 1 - fa / n) if n and m else None, R_FA_lo=max(0.0, 1 - ul / n) if n and m else None))
    return out

def poisson(k, cl=0.6827):
    """Exact central interval for k events (one-sided upper limit at the same level when k = 0)."""
    from scipy.stats import chi2
    if k == 0: return 0.0, float(chi2.ppf(cl, 2) / 2)
    a = (1 - cl) / 2; return float(chi2.ppf(a, 2 * k) / 2), float(chi2.ppf(1 - a, 2 * k + 2) / 2)

def tiers(path=None):
    """{signal_id: (tic, tier)} of the latest evidence scorecards (SILVER and GOLD rules: decision 0008)."""
    import json
    from .config import STATE
    p = path or STATE / "evidence" / "scorecards.json"
    return {x["signal_id"]: (x["tic"], x["tier"]) for x in json.loads(p.read_text())["cards"]} if p.exists() else {}

def headline(c, rows=None, cards=None, where=PROD):
    """The standard report (decision 0014): 'N vetted (C, R_FA), K known TOIs, M new; S SILVER; G GOLD' for all stars and for
    the searchable-dwarf samples. C: planets with expected SNR >= 9. R_FA: 1 - expected false alarms / N, 1-sigma Poisson range."""
    from . import sample
    rows = vetted(c) if rows is None else rows; cards = tiers() if cards is None else cards; out = []
    for name, w in sample.SAMPLES:
        tic = sample.members(c, w); r = [x for x in rows if x["tic"] in tic]; n = len(r)
        sel = f"({where}) AND tic IN (SELECT p.tic FROM star_props p JOIN targets t ON t.tic=p.tic WHERE {w})" if w else where
        cs = [b for b in completeness(c, sel) if b["snr"] in LABELS[4:]]; C = wilson(sum(b["recovered"] for b in cs), sum(b["injected"] for b in cs))
        e = escapes(c, "scramble", sel); k, m = sum(b["candidates"] for b in e["bins"]), e["copies"]; lo, hi = poisson(k)
        rfa = [max(0.0, 1 - x / m * len(tic) / n) if n and m else None for x in (k, hi, lo)]
        known = sum(x["cls"] == "known" for x in r); t = [v[1] for v in cards.values() if v[0] in tic]
        out.append(dict(sample=name, stars=len(tic), vetted=n, known=known, new=n - known, silver=t.count("SILVER"), gold=t.count("GOLD"), C=C[0], C_lo=C[1], C_hi=C[2],
                        injected=sum(b["injected"] for b in cs), R_FA=rfa[0], R_FA_lo=rfa[1], R_FA_hi=rfa[2], scrambles=m, escapes=k, per_1000_stars=1000 * n / len(tic) if tic else None))
    return out

def headline_md(H):
    """R_FA is a limit, not a value, until a scrambled copy of the sample has produced a CANDIDATE."""
    r = lambda h: "not measured" if h["R_FA"] is None else f">= {f(h['R_FA_lo'])} from {h['scrambles']} scrambles" if not h["escapes"] else f"{f(h['R_FA'])} ({f(h['R_FA_lo'])}-{f(h['R_FA_hi'])}) from {h['scrambles']} scrambles"
    return [f"- {h['sample']} ({h['stars']:,}): {h['vetted']} vetted (C {f(h['C'])} from {h['injected']} injections, R_FA {r(h)}), {h['known']} known TOIs, {h['new']} new; "
            f"{h['silver']} SILVER; {h['gold']} GOLD. {f(h['per_1000_stars'])} vetted per 1,000 stars." for h in H]

def f(x, nd=2): return "-" if x is None else f"{x:.{nd}f}"
def completeness_md(rows):
    return ["| expected SNR | injected | detected at P | recovered | C (1 sigma) |", "|---|---|---|---|---|"] + \
           [f"| {r['snr']} | {r['injected']} | {r['detected']} | {r['recovered']} | {f(r['C'])} ({f(r['lo'])}-{f(r['hi'])}) |" for r in rows if r["injected"]]
def escapes_md(scr, inv):
    return [f"| detected SNR | scrambled TCEs | CANDIDATEs | per 1k ({scr['copies']} copies) | inverted TCEs | CANDIDATEs | per 1k ({inv['copies']} copies) |",
            "|---|---|---|---|---|---|---|"] + \
           [f"| {a['snr']} | {a['tces']} | {a['candidates']} | {f(a['per_1000'])} | {b['tces']} | {b['candidates']} | {f(b['per_1000'])} |"
            for a, b in zip(scr["bins"], inv["bins"]) if a["tces"] or b["tces"]]
