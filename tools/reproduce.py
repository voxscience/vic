"""Trust test C5: recompute the headline numbers of the public README from the public data files only (no network, no data
folder, no private files). Run from the repository root: python tools/reproduce.py. Exits non-zero if any number differs.

  docs/calibration/data/gate_e92fa4f.json          regression gate of release e92fa4f (injections, scrambled/inverted copies, benchmark)
  docs/calibration/data/population_v5_e92fa4f.csv  every TOI of the pre-registered population (decision 0083) on release e92fa4f
  docs/calibration/results/RESULT_0058.md          blind calibration 0058 (per-label counts)"""
import csv, json, pathlib, re, sys
from scipy.stats import beta

D = pathlib.Path(__file__).resolve().parents[1] / "docs" / "calibration"
up1 = lambda k, n: float(beta.ppf(0.95, k + 1, n - k))         # one-sided 95% upper bound (decision 0069)
lo1 = lambda k, n: float(beta.ppf(0.05, k, n - k + 1))         # one-sided 95% lower bound
out, bad = [], []


def claim(name, got, expected):
    ok = got == expected; out.append(f"{'OK ' if ok else 'DIFF'} {name}: {got}" + ("" if ok else f" (README: {expected})"))
    if not ok: bad.append(name)


g = json.load(open(D / "data" / "gate_e92fa4f.json")); f = g["five"]; chk = dict(g["checks"])
lo = lambda s: 1e9 if s.startswith(">") else float(s.split("-")[0])
inj = [b for b in f["completeness"] if lo(b["snr"]) >= 9]
claim("injections recovered, expected SNR >= 9", f"{sum(b['recovered'] for b in inj)} of {sum(b['injected'] for b in inj)}", "132 of 188")
claim("scrambled copies: false candidates unrelated to the star", f"{chk['escapes']['now']} of {f['scramble']['copies']}", "1 of 488")
claim("scrambled copies: star's own catalogued signal", chk["escapes"]["leaks_now"], 12)
claim("inverted copies: false candidates", f"{sum(b['candidates'] for b in f['invert']['bins'])} of {f['invert']['copies']}", "0 of 100")
claim("benchmark TOIs found / kept of 210", f"{f['known']['found']} / {f['known']['kept']} of {f['known']['objects']}", "192 / 171 of 210")

R = list(csv.DictReader(open(D / "data" / "population_v5_e92fa4f.csv")))
F = [r for r in R if r["disposition"] in ("CP", "KP") and r["status"] == "found"]
k = sum(1 for r in F if r["flags"]); a, b = lo1(k, len(F)), up1(k, len(F))
claim("A4: confirmed planets lost to any vetting flag", f"{k} of {len(F)} = {100 * k / len(F):.1f}% (one-sided 95% bounds {100 * a:.1f}-{100 * b:.1f}%)", "39 of 1306 = 3.0% (one-sided 95% bounds 2.3-3.9%)")
S = [r for r in F if float(r["snr_red"] or 0) >= 12 and r["n_transits"] and float(r["n_transits"]) >= 3]
kc = sum(1 for r in S if r["verdict"] in ("CANDIDATE", "KNOWN"))
claim("A3b: strong confirmed planets (>= 3 transits) reaching CANDIDATE", f"{kc} of {len(S)} = {100 * kc / len(S):.1f}% (one-sided lower {100 * lo1(kc, len(S)):.1f}%)",
      "1126 of 1163 = 96.8% (one-sided lower 95.8%)")

t = (D / "results" / "RESULT_0058.md").read_text()
m = re.search(r"\| false_positive \| 60 \| (\d+) ", t); n_fp = int(m.group(1))
claim("B1: TFOP false positives in the top tier (0058)", f"{n_fp} of 60, one-sided upper {100 * up1(n_fp, 60):.1f}%", "0 of 60, one-sided upper 4.9%")
m = re.search(r"\| planet \| 60 \| (\d+) ", t); claim("B1: TFOP planets in the top tier (0058)", f"{m.group(1)} of 60", "1 of 60")

print("\n".join(out)); print(f"{len(out) - len(bad)} of {len(out)} numbers reproduced")
sys.exit(1 if bad else 0)
