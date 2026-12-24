"""Funnel of the live search per 1,000 stars, v2 against v3, and the same compared between similar stars. Read-only.

  python tools/funnel.py [database]      (default: the live database)"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import sqlite3, json, re, sys, math
from collections import Counter
DB = sys.argv[1] if len(sys.argv) > 1 else "/var/lib/vic/state/vic.db"; CUT = "2026-12-15T14:34"
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); q = lambda s, *a: c.execute(s, a).fetchall()
S = {t: (u >= CUT, n, m or 99, pr) for t, u, n, m, pr in q("SELECT r.tic, r.utc, r.nsec, t.tmag, t.priority FROM results r JOIN targets t ON t.tic=r.tic")}
G = [g for g in q("SELECT id, tic, kind, verdict, flags, snr, sde, rank, known FROM signals") if g[1] in S]; V = {i: (s, w, d) for i, s, w, d in q("SELECT signal_id, status, reasons, deep FROM reviews")}
try: T = {x["signal_id"]: x["tier"] for x in json.load(open(_p.Path(DB).parent / "evidence" / "scorecards.json"))["cards"]}
except OSError: T = {}
out = {}
for v in (False, True):
    n = sum(s[0] == v for s in S.values()); g = [x for x in G if S[x[1]][0] == v]; p = [x for x in g if x[2] == "periodic"]; new = [x for x in p if x[3] != "KNOWN"]; cand = [x for x in new if x[3] == "CANDIDATE"]; r = [V[x[0]] for x in g if x[0] in V]
    k = {"stars": n, "signals above the search limit": len(g), "  match a known object": sum(x[3] == "KNOWN" for x in g), "  single dips": sum(x[3] == "SINGLE" for x in g), "  new periodic": len(new), "CANDIDATE": len(cand), "reviewed": len(r), "  rejected in review": sum(x[0] == "REJECTED" for x in r),
         "  set aside (CAUTION, CHECK_PRIOR, CHECK_PIXELS, UPDATE)": sum(x[0] in ("CAUTION", "CHECK_PRIOR", "CHECK_PIXELS", "UPDATE") for x in r), "  passed review": sum(x[0] in ("SHORTLIST", "STRONG", "OUTBOX", "DEMOTED", "INCOMPLETE") for x in r), "    waiting for deep checks": sum(x[0] == "SHORTLIST" for x in r), "    INCOMPLETE": sum(x[0] == "INCOMPLETE" for x in r),
         "    DEMOTED by deep checks": sum(x[0] == "DEMOTED" for x in r), "    passed deep checks (STRONG, OUTBOX)": sum(x[0] in ("STRONG", "OUTBOX") for x in r), "SILVER": sum(T.get(x[0]) == "SILVER" for x in g), "GOLD": sum(T.get(x[0]) == "GOLD" for x in g)}
    out[v] = k; print("\n## why", "v3" if v else "v2"); weak = [x for x in new if x[3] != "CANDIDATE"]
    print("new periodic, not CANDIDATE", len(weak), "| no flag, below SNR 9 or SDE 10:", sum(not x[4] for x in weak)); F = Counter(f for x in weak for f in (x[4] or "").split(",") if f); print(" any flag:", F.most_common(12)); print(" only flag:", Counter(x[4] for x in weak if x[4] and "," not in x[4]).most_common(10))
    print(" strong (SNR>=9, SDE>=10), killed by flags:", sum(bool(x[4]) and x[5] >= 9 and x[6] >= 10 for x in weak), Counter(f for x in weak if x[5] >= 9 and x[6] >= 10 for f in (x[4] or "").split(",") if f).most_common(8))
    R = Counter()
    for s, w, d in r:
        if s != "REJECTED": continue
        try: L = json.loads(w)
        except (TypeError, ValueError): L = (w or "").split(";")
        R.update({re.sub(r"[-+]?\d[\d.e+-]*", "#", str(x).split(":")[0].split("(")[0]).strip()[:55] for x in (L if isinstance(L, list) else [L])})
    print(" review reasons:", R.most_common(10)); D = Counter()
    for s, w, d in r:
        if s == "DEMOTED": D.update({re.sub(r"[-+]?\d[\d.e+-]*", "#", str(x).split(":")[0].split("(")[0]).strip()[:55] for x in json.loads(d or "{}").get("reasons", [])})
    print(" deep reasons:", D.most_common(10))
print("\n| stage | v2 | per 1,000 | v3 | per 1,000 |\n|---|---|---|---|---|")
for k in out[True]: a, b = out[False], out[True]; print(f"| {k.strip()} | {a[k]} | {1000 * a[k] / a['stars']:.2f} | {b[k]} | {1000 * b[k] / b['stars']:.2f} |")
print("\nCANDIDATEs per 1,000 stars by brightness and sectors (v2 stars, v2 rate, v3 stars, v3 rate)"); C = {}; N = {}
key = lambda s: (min(int(s[2] // 1.5), 10), 1 if s[1] == 1 else 2 if s[1] <= 3 else 3 if s[1] <= 8 else 4)
for s in S.values(): N[(s[0], key(s))] = N.get((s[0], key(s)), 0) + 1
for x in G:
    if x[2] == "periodic" and x[3] == "CANDIDATE": z = (S[x[1]][0], key(S[x[1]])); C[z] = C.get(z, 0) + 1
K = sorted({z[1] for z in N if N.get((True, z[1]), 0) >= 500 and N.get((False, z[1]), 0) >= 500})
for k in K: print(f"Tmag {1.5 * k[0]:.1f}-{1.5 * k[0] + 1.5:.1f} sectors {['', '1', '2-3', '4-8', '9+'][k[1]]}: {N[(False, k)]} {1000 * C.get((False, k), 0) / N[(False, k)]:.2f} | {N[(True, k)]} {1000 * C.get((True, k), 0) / N[(True, k)]:.2f}")
e = sum(N[(True, k)] * C.get((False, k), 0) / N[(False, k)] for k in K); o = sum(C.get((True, k), 0) for k in K); print(f"v3 stars in shared bins {sum(N[(True, k)] for k in K)}: {o} CANDIDATEs, {e:.0f} expected at v2 rates")
