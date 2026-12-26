"""Trust test B4 (decision 0060): every record of a candidate refers to the same signal. For each outbox package the review fit
in the database (the quantity the checks used) is the reference; the manifest, data/*_parameters.ecsv, exofop_ctoi_fields.csv,
evidence/REPORT.md, VETTING_SUMMARY.pdf (pdftotext), the scorecard card and predicted_transits.csv must carry the same signal id,
period within 1e-4 relative (or within the printed rounding), and depth within 1 sigma (and within printed rounding).
Never on the live root: run on a snapshot.
  VIC_ROOT=<snapshot root> python tools/correlate.py [OUT.md]"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import csv, glob, json, os, re, sqlite3, subprocess, sys, collections
from vic.config import ROOT

PREL = 1e-4


def _num(s):
    try: return float(s)
    except (TypeError, ValueError): return None


def _close_p(ref, val, printed_digits=None):
    if val is None: return False
    tol = max(PREL * ref, 0.5 * 10 ** -printed_digits if printed_digits is not None else 0)
    return abs(val - ref) <= tol


def _close_d(ref, err, val, printed_digits=0):
    if val is None: return False
    return abs(val - ref) <= max(err, 0.5 * 10 ** -printed_digits)


def _digits(s):
    s = str(s).strip(); return len(s.split(".")[1]) if "." in s else 0


def check(pkg, fit, sid, cards):
    P, D, De = fit["period"], fit["depth_ppm"], fit["depth_err_ppm"]
    out = []                                                     # (record, field, ok, detail)
    m = json.load(open(pkg / "manifest.json"))
    out += [("manifest", "signal_id", m["signal_id"] == sid, m["signal_id"]),
            ("manifest", "period", _close_p(P, m["period"]), m["period"]),
            ("manifest", "depth", _close_d(D, De, m["depth_ppm"]), m["depth_ppm"])]
    for f in glob.glob(str(pkg / "data" / "*_parameters.ecsv")):
        rows = {l.split()[0]: l.split()[1] for l in open(f) if not l.startswith("#") and len(l.split()) >= 2}
        out += [("parameters.ecsv", "period", _close_p(P, _num(rows.get("period"))), rows.get("period")),
                ("parameters.ecsv", "depth", _close_d(D, De, _num(rows.get("depth_ppm"))), rows.get("depth_ppm"))]
    f = pkg / "exofop_ctoi_fields.csv"
    if f.exists():
        r = next(csv.DictReader(open(f)))
        out += [("exofop_ctoi_fields", "period", _close_p(P, _num(r["Period (days)"]), _digits(r["Period (days)"])), r["Period (days)"]),
                ("exofop_ctoi_fields", "depth", _close_d(D, De, _num(r["Depth (ppm)"]), _digits(r["Depth (ppm)"])), r["Depth (ppm)"])]
    f = pkg / "evidence" / "REPORT.md"
    if f.exists():
        t = open(f).read()
        mp = re.search(r"\| Period \(days\) \| ([\d.]+) \|", t); md = re.search(r"\| Depth \(ppm\) \| ([\d.]+) \|", t)
        out += [("REPORT.md", "period", bool(mp) and _close_p(P, _num(mp.group(1)), _digits(mp.group(1))), mp and mp.group(1)),
                ("REPORT.md", "depth", bool(md) and _close_d(D, De, _num(md.group(1)), _digits(md.group(1))), md and md.group(1))]
    f = pkg / "VETTING_SUMMARY.pdf"
    if f.exists():
        t = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, text=True).stdout
        mp = re.search(r"Period\s+([\d.]+)\s*\+/-", t); md = re.search(r"Depth\s+([\d.]+)\s*\+/-", t)
        out += [("VETTING_SUMMARY.pdf", "period", bool(mp) and _close_p(P, _num(mp.group(1)), _digits(mp.group(1))), mp and mp.group(1)),
                ("VETTING_SUMMARY.pdf", "depth", bool(md) and _close_d(D, De, _num(md.group(1)), _digits(md.group(1))), md and md.group(1))]
    c = cards.get(sid)
    out.append(("scorecard", "present", c is not None, None))
    if c is not None: out.append(("scorecard", "period", _close_p(P, c["period"], _digits(c["period"])), c["period"]))
    f = pkg / "predicted_transits.csv"
    if f.exists():
        rows = list(csv.DictReader(open(f)))
        if len(rows) >= 2:
            p2 = (float(rows[1]["mid_bjd_tdb"]) - float(rows[0]["mid_bjd_tdb"])) / (int(rows[1]["epoch"]) - int(rows[0]["epoch"]))
            out.append(("predicted_transits", "spacing", _close_p(P, p2, 5), round(p2, 6)))
            e0 = int(rows[0]["epoch"]); pred = fit["epoch_bjd"] + e0 * P
            out.append(("predicted_transits", "epoch", abs(float(rows[0]["mid_bjd_tdb"]) - pred) < 1e-4, rows[0]["mid_bjd_tdb"]))
    return out


def b3_fields(pkg, fit, sig):
    """Trust test B3: each number printed in REPORT.md equals the quantity the deciding check used (rounded as printed).
    Vetting rows come from the search's vet() (signals table, the flags' inputs); signal rows and the density row from the
    review fit (the review's reasons use rho_max_ratio, decision 0059)."""
    f = pkg / "evidence" / "REPORT.md"
    if not f.exists(): return [("REPORT.md", "present", False, None)]
    t = open(f).read(); out = []
    def row(label):
        m = re.search(r"\| " + re.escape(label) + r"[^|]*\| (?:p = )?([-\d.e+]+)", t); return m.group(1) if m else None
    want = [("Odd/even depth difference", sig["odd_even_sig"]), ("Secondary eclipse (phase 0.25-0.75)", sig["secondary_sig"]),
            ("In-transit centroid shift", sig["centroid_sig"]), ("Largest single-transit share of signal", sig["max_single_frac"]),
            ("Fitted depth significance", fit.get("depth_snr")), ("Depth consistent across sectors", fit.get("sector_consistency_p"))]
    for label, val in want:
        got = row(label)
        out.append(("REPORT.md", label, got is not None and val is not None and abs(float(got) - val) <= 0.51 * 10 ** -_digits(got) + 1e-9 * abs(val)
                    if got and "e" not in got else got is not None and val is not None and abs(float(got) / val - 1) < 0.05, got))
    if "rho_max_ratio" not in fit and fit.get("rho_ratio") is not None:
        # fit stored before decision 0059 (8236a19, 2026-12-14): that review was decided on rho_ratio, so the row must print it,
        # labelled as the old rule (review.render_report)
        got = row("Transit-implied stellar density (fitted b) / catalogue density")
        out.append(("REPORT.md", "density = rho_ratio of the pre-0059 rule that decided it", got is not None and abs(float(got) / fit["rho_ratio"] - 1) < 0.05, got))
    elif "Transit-derived / catalogue stellar density" in t:
        out.append(("REPORT.md", "density row prints rho_ratio, not the deciding rho_max_ratio (0059)", False, row("Transit-derived / catalogue stellar density")))
    else:
        got = row("Max transit-implied stellar density")
        val = fit.get("rho_max_ratio")
        out.append(("REPORT.md", "density = rho_max_ratio", got is not None and val is not None and abs(float(got) / val - 1) < 0.05, got))
    return out


def public_records(pub, c, cards):
    """B4 for the public records (PUBLIC_REPO=<checkout of the public repository>): each vetting sheet JSON and each row of
    candidates/README.md must refer to the object's current signal (the scorecard card's signal id), with period within 1e-4
    relative (or the printed rounding) and depth within 1 sigma of the review fit."""
    out = {}
    def ref(tic, P):
        for cd in cards.values():
            if cd["tic"] == tic and abs(cd["period"] / P - 1) < 1e-3: return cd
        return None
    def fit(sid):
        r = c.execute("select fit from reviews where signal_id=?", (sid,)).fetchone(); return json.loads(r[0]) if r else None
    for js in sorted(glob.glob(str(pub / "candidates" / "vetting_sheets" / "*_vetting_sheet.json"))):
        d = json.load(open(js)); tic = int(d["tic"]); cd = ref(tic, d["period"]); key = "public sheet " + _p.Path(js).name
        if cd is None: out[key] = [("scorecard", "card for this object", False, None)]; continue
        sid = int(str(d.get("fit_package", "")).split("_s")[-1] or 0); f = fit(cd["signal_id"]) or {}
        dep, err = (f.get("depth_ppm") or f.get("depth", 0) * 1e6), (f.get("depth_err_ppm") or f.get("depth_err", 0) * 1e6)
        out[key] = [("public sheet", "signal id = card's", sid == cd["signal_id"], f"{sid} vs {cd['signal_id']}"),
                    ("public sheet", "period", bool(f) and abs(d["period"] / f["period"] - 1) <= PREL, f"{d['period']} vs {f.get('period')}"),
                    ("public sheet", "depth within 1 sigma", bool(f) and abs(d["depth_ppm"] - dep) <= max(err, 1e-9), f"{d['depth_ppm']:.0f} vs {dep:.0f}+-{err:.0f}")]
    rd = pub / "candidates" / "README.md"
    if rd.exists():
        for line in open(rd):
            m = re.match(r"\| TIC (\d+) \| ([\d.]+) \| (\d+) ± (\d+) \|", line)
            if not m: continue
            tic, P, dep = int(m[1]), float(m[2]), float(m[3]); cd = ref(tic, P); key = f"public candidate list TIC {tic}"
            if cd is None: out[key] = [("scorecard", "card for this object", False, None)]; continue
            f = fit(cd["signal_id"]) or {}; fd = f.get("depth_ppm") or f.get("depth", 0) * 1e6; fe = f.get("depth_err_ppm") or f.get("depth_err", 0) * 1e6
            out[key] = [("public candidate list", "period (printed 5 decimals)", bool(f) and abs(P - f["period"]) <= 0.5e-5 + PREL * P, f"{P} vs {f.get('period')}"),
                        ("public candidate list", "depth within 1 sigma (printed rounding)", bool(f) and abs(dep - fd) <= max(fe, 1e-9) + 0.5, f"{dep:.0f} vs {fd:.0f}+-{fe:.0f}")]
    return out


def main():
    assert "/var/lib/vic" not in str(ROOT), "run on a snapshot, never the live root"
    c = sqlite3.connect(f"file:{ROOT / 'state' / 'vic.db'}?mode=ro", uri=True)
    cards = {x["signal_id"]: x for x in json.load(open(ROOT / "state" / "evidence" / "scorecards.json"))["cards"]}
    res, bad = {}, collections.Counter()
    for mf in sorted(glob.glob(str(ROOT / "outbox" / "*" / "manifest.json"))):
        pkg = _p.Path(mf).parent; sid = json.load(open(mf))["signal_id"]
        r = c.execute("select fit from reviews where signal_id=?", (sid,)).fetchone()
        if not r: res[pkg.name] = [("database", "review row", False, None)]; continue
        res[pkg.name] = check(pkg, json.loads(r[0]), sid, cards)
        if os.environ.get("B3"):
            sr = c.execute("select odd_even_sig, secondary_sig, centroid_sig, max_single_frac from signals where id=?", (sid,)).fetchone()
            res[pkg.name] = ([("signals table", "row for this signal id (the vetting numbers' source)", False, sid)] if sr is None else
                             b3_fields(pkg, json.loads(r[0]), dict(zip(("odd_even_sig", "secondary_sig", "centroid_sig", "max_single_frac"), sr))))
    if os.environ.get("PUBLIC_REPO"):
        res.update(public_records(_p.Path(os.environ["PUBLIC_REPO"]), c, cards))
    n = len(res); okp = [k for k, v in res.items() if all(x[2] for x in v)]
    L = ["# B3 report fields" if os.environ.get("B3") else "# B4 data correlation", "", f"Packages: {n}; fully consistent: {len(okp)} ({len(okp) / max(n, 1):.1%}). Pass mark: 100%.",
         "Reference: the review fit in the database (period, depth, depth error), which the checks use.", "",
         "| Record | Field | Disagreements |", "|---|---|---|"]
    for k, v in res.items():
        for rec, fld, ok, _ in v:
            if not ok: bad[(rec, fld)] += 1
    for (rec, fld), k in bad.most_common(): L.append(f"| {rec} | {fld} | {k} |")
    L += ["", "## Packages with a disagreement (first 40)", ""]
    for k, v in list(res.items()):
        b = [f"{rec}.{fld}={det}" for rec, fld, ok, det in v if not ok]
        if b and len(L) < 80: L.append(f"- {k}: " + "; ".join(b))
    txt = "\n".join(L) + "\n"; print(txt)
    if len(sys.argv) > 1: open(sys.argv[1], "w").write(txt)
    return 0 if len(okp) == n else 1


if __name__ == "__main__":
    sys.exit(main())
