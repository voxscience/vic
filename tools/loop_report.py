"""Learning-loop improvement report (R Carter 2026-12-23: measure learning improvement per test).
Reads docs/calibration/loop_metrics.jsonl (one row per measured metric per loop iteration) and prints, per test and metric, the
history with 95% Wilson intervals and the change from the first to the latest iteration. Improvement is called only when the
intervals do not overlap in the better direction (decision 0069 style); otherwise 'not resolved'.
Usage: python tools/loop_report.py [out.md]"""
import sys, json, pathlib, collections
root = pathlib.Path(__file__).resolve().parents[1]
rows = [json.loads(l) for l in open(root / "docs/calibration/loop_metrics.jsonl") if l.strip()]
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return p, max(0, c - h), min(1, c + h)
def fmt(r):
    if r.get("n"):
        p, lo, hi = wilson(r["k"], r["n"]); return f"{r['k']}/{r['n']} ({100*p:.1f}%, {100*lo:.1f}-{100*hi:.1f})", (p, lo, hi)
    return f"{r.get('value')} {r.get('unit', '')}".strip(), None
L = ["# Learning-loop improvement by test", "", "| Test | Metric | Iterations (value, 95% interval) | First -> latest | Verdict |", "|---|---|---|---|---|"]
by = collections.defaultdict(list)
for r in rows: by[(r["test"], r["metric"])].append(r)
for (t, m), R in sorted(by.items()):
    R.sort(key=lambda r: r["iter"]); hist = "; ".join(f"it{r['iter']}: {fmt(r)[0]} [{r['change']}]" for r in R)
    a, b = fmt(R[0])[1], fmt(R[-1])[1]; verdict = "single measurement"
    if len(R) > 1:
        if a and b:
            lower = R[0]["better"] == "lower"
            if (b[2] < a[1]) if lower else (b[1] > a[2]): verdict = "IMPROVED (intervals separate)"
            elif (b[1] > a[2]) if lower else (b[2] < a[1]): verdict = "WORSE (intervals separate)"
            else: verdict = "change not resolved (intervals overlap)"
        else:
            va, vb = R[0].get("value"), R[-1].get("value")
            verdict = "lower" if vb < va else "higher" if vb > va else "same"
    L.append(f"| {t} | {m} | {hist} | {fmt(R[0])[0]} -> {fmt(R[-1])[0]} | {verdict} |")
L += ["", "Read each false-flag row with its catch-rate row: a flag that stops rejecting planets by also catching fewer false positives",
      "has traded, not improved. Rows marked development are not adoption evidence: adoption needs the independent validation draw",
      "and a trial gate (decision records). Values are appended by the session after each measurement (docs/calibration/loop_metrics.jsonl)."]
out = "\n".join(L); print(out)
if len(sys.argv) > 1: pathlib.Path(sys.argv[1]).write_text(out + "\n")
