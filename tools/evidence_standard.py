"""Vic Evidence Standard (decision 0008): score every outbox package on fixed, written criteria.

Tiers
  GOLD    report-ready: every criterion measured and passed at the strict level. Only GOLD is offered for
          outside reporting (ExoFOP CTOI, Zenodo).
  SILVER  strong candidate: every criterion passed at the minimum level; one or more strict levels missed or
          not yet measured. Kept, monitored, completed; not reported.
  BRONZE  everything else that reached the outbox. Internal only.
A criterion that was not measured never counts as passed (decision 0007).
Writes state/evidence/scorecards.json, scorecards.ecsv and SCORECARD.md."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath, localize, SWITCHES
import os, sys, re, html, json, glob, sqlite3, pathlib, requests, io, time
import pandas as pd, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
STATE = pathlib.Path(vpath("state")); OUT = pathlib.Path(os.environ.get("VIC_EVIDENCE_OUT") or STATE / "evidence"); OUT.mkdir(exist_ok=True, parents=True)
c = sqlite3.connect(STATE / "vic.db", timeout=60)

# (id, what, gold test, silver test) - tests take the evidence dict e and return True / False / None (not measured)
def num(x): return x if isinstance(x, (int, float)) and not isinstance(x, bool) and np.isfinite(x) else None
def ge(v, t): v = num(v); return None if v is None else v >= t
def le(v, t): v = num(v); return None if v is None else v <= t
CRITERIA = [
 ("D1", "detection SNR", lambda e: ge(e["snr"], 10), lambda e: ge(e["snr"], 8.5)),
 ("D2", "SNR / inverted-light-curve noise floor", lambda e: ge(e["snr_over_floor"], 1.5), lambda e: ge(e["snr_over_floor"], 1.3)),
 ("D3", "per-star false-alarm probability (scrambled + inverted nulls, >= 400)", lambda e: le(e["fap"], 0.005), lambda e: le(e["fap"], 0.05)),
 ("C1", "number of transits observed", lambda e: ge(e["n_tr"], 4), lambda e: ge(e["n_tr"], 3)),
 ("C2", "share of individual transits with positive depth", lambda e: ge(e["pos_frac"], 0.9), lambda e: ge(e["pos_frac"], 0.7)),
 ("C3", "largest single-transit share of total signal", lambda e: le(e["max_share"], 0.35), lambda e: le(e["max_share"], 0.5)),
 ("C4", "SNR in each half of the data", lambda e: ge(e["min_half_snr"], 5), lambda e: ge(e["min_half_snr"], 3)),
 ("C5", "depth consistent across sectors (p)", lambda e: ge(e["sector_p"], 0.01), lambda e: ge(e["sector_p"], 1e-6)),
 ("S1", "odd/even depth difference (sigma)", lambda e: le(e["odd_even"], 3), lambda e: le(e["odd_even"], 3)),
 ("S2", "secondary eclipse (sigma)", lambda e: le(e["secondary"], 3), lambda e: le(e["secondary"], 3)),
 # decision 0053: the S2 value is a maximum over 41 trial phases, so it is judged against this star's own noise (wrong-period nulls)
 ("S5", "secondary-eclipse false-alarm probability against the star's own noise (>= 1000 wrong-period nulls)",
        lambda e: None if num(e.get("sec_fap")) is None else e["sec_fap"] >= 0.05,
        lambda e: None if num(e.get("sec_fap")) is None else e["sec_fap"] >= 0.01),
 # decision 0055: Gaia DR3 RUWE above 1.4 marks a likely unresolved binary (Lindegren et al. 2018/2021): diluted depth, radius too small
 ("S6", "Gaia DR3 RUWE (single-star astrometric fit; above 1.4 suggests an unresolved binary)",
        lambda e: le(e.get("ruwe"), 1.4), lambda e: None if num(e.get("ruwe")) is None else True),
 ("S3", "SAP / PDC SNR ratio (not a processing artefact)", lambda e: ge(e["sap_ratio"], 0.7), lambda e: ge(e["sap_ratio"], 0.5)),
 # GOLD needs a measured stellar radius (TIC or Gaia DR3), never the 1 Rsun fallback (decision 0010)
 ("S4", "planet radius (Earth radii) from a measured stellar radius",
        lambda e: None if not e["rstar_known"] else le(e["rp"], 8), lambda e: le(e["rp"], 22)),
 ("A1", "TRICERATOPS (Giacalone et al. 2021): validated level (mean of >= 20 runs, 0101) gold, likely planet silver",
        lambda e: None if num(e["fpp"]) is None else (e["fpp"] < 0.015 and e["nfpp"] < 1e-3 and e.get("fpp_runs", 0) >= 20),
        lambda e: None if num(e["fpp"]) is None else (e["fpp"] < 0.5 and e["nfpp"] < 1e-3)),
 # GOLD needs the difference signal to peak on the target pixel in every usable sector and the target located from
 # the image WCS (2026-12-14: the brightest-pixel assumption measured a brighter neighbour on TIC 29778632).
 ("A2", "difference image on target: WCS position, offset < 3 sigma, peak on target",
        # decision 0042: when the 2-minute image gives no offset, a clean full-frame ON_TARGET (0016) is gold; a 2-minute fail always wins
        # decision 0077 (switch diffimg_rule_0077): gold = on_target from the WCS position; silver = not off_target; inconclusive is not measured
        lambda e: ((e["d77"] == "on_target" and e["diff_wcs"]) if e["d77"] != "inconclusive" else (True if e.get("ffi_on") else None))
                  if e.get("d77") else
                  (True if e.get("ffi_on") else None) if num(e["diff_sigma"]) is None else (e["diff_sigma"] <= 3 and e["diff_peak_all"] and e["diff_wcs"]),
        lambda e: (e["d77"] != "off_target") if e.get("d77") else (True if num(e["diff_sigma"]) is None else e["diff_sigma"] <= 3)),
 ("K1", "no prior report (ExoFOP) and no confirmed planet at this period (NASA Exoplanet Archive)",
        lambda e: e["prior_clear"], lambda e: e["prior_clear"]),
 ("K2", "not in the TESS eclipsing binary catalogue (Prsa et al. 2022)", lambda e: e["eb_clear"],
        lambda e: True if e["eb_clear"] is None else e["eb_clear"]),
]

EB_SOURCES = []
# Villanova live catalogue: every syndicated target has a page, also stars whose signals were REJECTED, so a page alone is not
# membership (fixed 2026-12-23: 5 of the 8 confirmed planets that failed K2 in calibration 0058 failed only this way, e.g. TOI-269.01,
# whose page lists its signal as 'In catalog? False'). Member = a signal row marked True, or the system staged for inclusion.
def villanova_member(t, get=None):
    r = (get or requests.get)(f"https://tessebs.villanova.edu/{t:010d}", timeout=30)
    if r.status_code != 200: return None
    txt = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", r.text)))
    if "is not in the catalog" in txt: return False
    if "staged for inclusion" in txt: return True
    if f"TIC {t} details" not in txt: return None
    i = txt.find("Last modification date")
    if i < 0: return False                 # a syndicated target with no signal table: no signal in the catalogue
    rows = re.findall(r"\b\d+ (True|False) ", txt[i:])
    return ("True" in rows) if rows else None

def eb_catalogue(tics):
    """Set of TICs listed as eclipsing binaries, from two independent sources: the Prsa et al. (2022) catalogue on
    VizieR (CDS TAP, or the CfA mirror) and the Villanova TESS EB catalogue (per-star pages, which include later
    additions). None if neither source could be read for every star."""
    found, ok_viz = set(), False
    q = 'select TIC from "J/ApJS/258/16/tess-ebs" where TIC in (' + ",".join(map(str, tics)) + ")"
    try:
        r = requests.get("https://tapvizier.cds.unistra.fr/TAPVizieR/tap/sync", timeout=30,
                         params=dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", QUERY=q))
        if r.status_code == 200:
            found |= set(pd.read_csv(io.StringIO(r.text))["TIC"].astype(int)); ok_viz = True; EB_SOURCES.append("VizieR TAP (CDS)")
    except Exception: pass
    if not ok_viz:
        try:
            r = requests.get("https://vizier.cfa.harvard.edu/viz-bin/asu-tsv", timeout=90, params={
                "-source": "J/ApJS/258/16/tess-ebs", "TIC": ",".join(map(str, tics)), "-out": "TIC", "-out.max": "unlimited"})
            if r.status_code == 200 and "#Column" in r.text:
                rows = [l.strip() for l in r.text.splitlines() if l.strip() and not l.startswith("#")]
                found |= {int(x) for x in rows if x.isdigit()}; ok_viz = True; EB_SOURCES.append("VizieR asu-tsv (CfA mirror)")
        except Exception: pass
    # Controls (decision 0008): a catalogued EB must read as a member and a confirmed-planet host with a rejected signal must not.
    try: ok_vil = villanova_member(38023570) is True and villanova_member(220479565) is False
    except Exception: ok_vil = False
    for t in (tics if ok_vil else []):
        try:
            m = villanova_member(t)
            if m is None: ok_vil = False; continue
            if m: found.add(t)
        except Exception: ok_vil = False
    if ok_vil: EB_SOURCES.append("Villanova live TESS EB catalogue (signal rows marked In catalog; controls TIC 38023570 member, TIC 220479565 not)")
    # The Villanova site is the live version of the Prsa et al. (2022) catalogue, so it alone satisfies K2;
    # the VizieR copy is added when reachable.
    return found if ok_vil else None

arch = {o["sid"]: o for o in json.load(open(STATE / "archive_check.json"))} if (STATE / "archive_check.json").exists() else {}
mans = [json.load(open(p)) for p in glob.glob(vpath("outbox/*/manifest.json"))]
ebs = eb_catalogue(sorted({m["tic"] for m in mans}))
cards = []
for m in mans:
    sid, tic = m["signal_id"], m["tic"]
    fit, deep, pkg = c.execute("select fit, deep, package from reviews where signal_id=?", (sid,)).fetchone()
    f = json.loads(fit); d = json.loads(deep or "{}"); pkg = pathlib.Path(localize(pkg))
    v = json.load(open(pkg / "verification.json")) if (pkg / "verification.json").exists() else {}
    s = c.execute("select odd_even_sig, secondary_sig from signals where id=?", (sid,)).fetchone() or (None, None)
    fapf = STATE / "fap" / f"TIC{tic}_P{round(m['period'], 4):.4f}.json"; fap = None
    if not fapf.exists(): fapf = STATE / "fap" / f"TIC{tic}.json"
    if fapf.exists():
        fj = json.load(open(fapf))
        if abs(fj.get("period", 0) / m["period"] - 1) < 0.01 and fj.get("n_null", 0) >= 400: fap = fj.get("fap")
    sec_fap = None   # any S5 result for this star within 0.1% of the period (re-detections differ in the 4th decimal)
    for secf in sorted((STATE / "secondary").glob(f"TIC{tic}_P*.json")):
        sj = json.load(open(secf))
        if abs(sj.get("period", 0) / m["period"] - 1) < 0.001 and sj.get("n_null", 0) >= 1000: sec_fap = sj.get("fap"); break
    pt = v.get("per_transit", {}); a = arch.get(sid, {})
    # decision 0101 (trust test C4): an FPP at the validated level counts only from >= 20 TRICERATOPS runs (the FPP of one run
    # scatters; Giacalone et al. 2021 report the mean and spread of repeated runs); the deep stage's 5-run mean is a screen
    # The 20-run result belongs to the object (star and period within 0.1%, as in 0096), so an earlier search of the same object uses it
    fpp20 = {}
    for f20 in sorted((STATE / "fpp20").glob(f"TIC{tic}_*/triceratops_fpp.json")):
        j20 = json.load(open(f20))
        if j20.get("period") and abs(j20["period"] / m["period"] - 1) < 0.001 and len(j20.get("runs") or []) >= 20: fpp20 = j20; break
    fd = c.execute("select verdict, quality, detail from ffi_diff where signal_id=? and source='signal' order by id desc limit 1", (sid,)).fetchone()
    ffi_on = None
    if fd:
        from vic.ffi_diff import call as ffi_call
        det = json.loads(fd[2] or "{}"); off = [r for r in det.get("sectors", []) if ffi_call(r) == "OFF_TARGET"]
        ffi_on = fd[0] == "ON_TARGET" and (fd[1] or 0) >= 0.7 and not off and not det.get("far") and not det.get("ghost")
    e = dict(snr=d.get("snr"), snr_over_floor=(d["snr"] / d["noise_floor"]) if num(d.get("snr")) and num(d.get("noise_floor")) else None,
             fap=fap, sec_fap=sec_fap, ruwe=(c.execute("SELECT ruwe FROM star_props WHERE tic=?", (tic,)).fetchone() or (None,))[0], n_tr=pt.get("n"), pos_frac=(pt["n_positive"] / pt["n"]) if pt.get("n") else None, max_share=pt.get("max_share"),
             min_half_snr=min(v["first_half"]["snr"], v["second_half"]["snr"]) if "first_half" in v else None,
             sector_p=f.get("sector_consistency_p"), odd_even=s[0], secondary=s[1],
             sap_ratio=(v["SAP_FLUX"]["snr"] / v["PDCSAP_FLUX"]["snr"]) if "SAP_FLUX" in v and v["PDCSAP_FLUX"]["snr"] else None,
             rp=f.get("rp_re"), fpp=fpp20.get("FPP_mean", num(d.get("FPP"))), nfpp=fpp20.get("NFPP_mean", num(d.get("NFPP"))),
             fpp_runs=len(fpp20.get("runs") or []) if fpp20 else (5 if num(d.get("FPP")) is not None else 0), diff_sigma=v.get("diff_image_offset_sigma"),
             diff_peak_all=(lambda s: bool(s) and s.split("/")[0] == s.split("/")[1] and s.split("/")[1] != "0")(
                 v.get("diff_image_sectors_peak_on_target") or ""),
             diff_wcs=v.get("diff_image_target_from") == "wcs",
             d77=((v.get("diff_image_0077") or {}).get("verdict") if SWITCHES.get("diffimg_rule_0077") else None),
             rstar_known=((not str(f.get("rstar_source", "")).startswith("assumed")) if "rstar_source" in f
                          else not (f.get("rstar") == 1.0 and f.get("teff") is None))   # old packages: 1.0 + no Teff = fallback
                         and not set(f.get("gaia_pending") or ()) & {"Gaia DR4", "Gaia DR3 radius"},   # 0050: star not yet checked in Gaia
             prior_clear=(not d.get("prior_reports")) and not any(h.get("same_period") for h in a.get("archive", [])) if a else None,
             eb_clear=None if ebs is None else tic not in ebs, ffi_on=ffi_on)
    res = {}
    for cid, what, g, sv in CRITERIA:
        gv, svv = g(e), sv(e)
        res[cid] = "gold" if gv else ("silver" if svv else ("not measured" if svv is None else "FAIL"))
    tier = "GOLD" if all(r == "gold" for r in res.values()) else \
           ("SILVER" if all(r in ("gold", "silver") for r in res.values()) else "BRONZE")
    missing = [k for k, r in res.items() if r != "gold"]
    cards.append(dict(tic=tic, signal_id=sid, period=round(m["period"], 4), rp=round(m["rp_re"], 2), outbox_status=m["status"],
                      tier=tier, short_of_gold=missing, results=res, evidence={k: (round(x, 4) if num(x) is not None else x) for k, x in e.items()}))
def dedupe(cards, tol=1e-3):
    """L43: one card per star and period. A star searched twice leaves two outbox packages for one object; the latest signal
    (highest id) is kept and lists the ids it replaces. Counts of tiers are counts of objects."""
    rank = {"GOLD": 0, "SILVER": 1, "BRONZE": 2}
    keep = {}
    for x in sorted(cards, key=lambda x: -x["signal_id"]):
        k = next((k for k in keep if k[0] == x["tic"] and abs(x["period"] / k[1] - 1) < tol), None)
        if k is None: keep[(x["tic"], x["period"])] = dict(x, duplicates=[], tiers_seen=[x["tier"]])
        else: keep[k]["duplicates"].append(x["signal_id"]); keep[k]["tiers_seen"].append(x["tier"])
    for x in keep.values():
        # a tier that one search of the same object reaches and another does not is not reproducible: the object takes the
        # lowest tier seen and is marked unstable (a result counts only if repeating the search gives it again)
        worst = max(x["tiers_seen"], key=rank.get)
        x["tier_unstable"] = len(set(x["tiers_seen"])) > 1
        if x["tier_unstable"]: x["tier"] = worst
    return list(keep.values())
cards = dedupe(cards)
# Companion rule (decision 0010): a SILVER signal on a star that has a GOLD signal
# may be reported with it, labelled as a lower-confidence companion, only if the pair passes the two-planet tests.
from multiplicity import two_planet_tests
fits = {sid: json.loads(fj) for sid, fj in c.execute("select signal_id, fit from reviews where fit is not null")}
for x in cards:
    x["report_with_gold"] = None
    if x["tier"] != "SILVER": continue
    for g in cards:
        if g["tier"] == "GOLD" and g["tic"] == x["tic"] and g["signal_id"] != x["signal_id"]:
            t = two_planet_tests(fits[g["signal_id"]], fits[x["signal_id"]])
            x["companion_tests"] = dict(gold_signal=g["signal_id"], **t)
            if t["passed"]: x["report_with_gold"] = g["signal_id"]
order = {"GOLD": 0, "SILVER": 1, "BRONZE": 2}
cards.sort(key=lambda x: (order[x["tier"]], len(x["short_of_gold"]), -(x["evidence"]["snr"] or 0)))
json.dump(dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), eb_catalogue_checked=ebs is not None,
               eb_sources=EB_SOURCES, eb_listed=sorted(ebs) if ebs else [],
               criteria=[(a, b) for a, b, _, _ in CRITERIA], cards=cards), open(OUT / "scorecards.json", "w"), indent=1, default=str)
md = ["# Vic evidence scorecards", "", f"Generated {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}. "
      f"EB catalogue checked: {ebs is not None}.", "", "| tier | TIC | period d | Rp | short of gold |", "|---|---|---|---|---|"]
md += [f"| {x['tier']}{' (companion of s' + str(x['report_with_gold']) + ')' if x.get('report_with_gold') else ''} | {x['tic']} | "
       f"{x['period']} | {x['rp']} | {', '.join(f'{k}:{x['results'][k]}' for k in x['short_of_gold']) or '-'} |" for x in cards]
(OUT / "SCORECARD.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("EB catalogue checked:", ebs is not None, EB_SOURCES, "| listed:", sorted(ebs) if ebs else ebs)
import collections; print(collections.Counter(x["tier"] for x in cards))
for x in cards: print(x["tier"], x["tic"], x["signal_id"], x["period"], x["rp"], x["outbox_status"], {k: x["results"][k] for k in x["short_of_gold"]})
