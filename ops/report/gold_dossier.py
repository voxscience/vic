"""M4: one review dossier for the distinct GOLD planets (decision 0008 tiers, A2 via decision 0042).
Reads live results only; writes /var/lib/vic/outbox/GOLD_DOSSIER_<date>/. Sends nothing, posts nothing.
Each planet gets a fresh ExoFOP + NASA Exoplanet Archive look (read-only GETs with the TIC id only)."""
import json, sqlite3, pathlib, datetime, math, requests, shutil, sys

ROOT = pathlib.Path("/var/lib/vic")
NOW = datetime.datetime.now(datetime.timezone.utc)
OUT = ROOT / "outbox" / f"GOLD_DOSSIER_{NOW:%Y-%m-%d}"
OUT.mkdir(exist_ok=True)
db = sqlite3.connect(f"file:{ROOT}/state/vic.db?mode=ro", uri=True)
sc = json.load(open(ROOT / "state/evidence/scorecards.json"))
crit = dict(sc["criteria"])
# distinct planets: same tic, period within 1e-3 relative, graded by the NEWEST package (decision 0046);
# a planet is in the dossier only if its newest package is GOLD. Older GOLD packages of it are listed as dups.
groups = []
for c in sorted(sc["cards"], key=lambda c: -c["signal_id"]):
    for p in groups:
        if p["tic"] == c["tic"] and abs(p["period"] - c["period"]) / c["period"] < 1e-3:
            p["all"].append(c); break
    else:
        groups.append(dict(tic=c["tic"], period=c["period"], all=[c]))
# 0046 as amended: the newest FULLY MEASURED package decides (a newer copy still waiting for a measurement does not)
_tried = {sid for (sid,) in db.execute("SELECT DISTINCT signal_id FROM ffi_diff WHERE source='signal'")}
_nm = lambda x: {k for k, v in x["results"].items() if v == "not measured"} | (
    {"A2"} if x["evidence"].get("diff_sigma") is None and x["signal_id"] not in _tried else set())
for g in groups:
    never = set.intersection(*(_nm(x) for x in g["all"]))
    g["card"] = next(x for x in g["all"] if _nm(x) <= never)
    g["older"] = [x for x in g["all"] if x is not g["card"]]
planets = [dict(tic=g["tic"], period=g["period"], card=g["card"], dups=[o["signal_id"] for o in g["older"] if o["tier"] == "GOLD"])
           for g in groups if g["card"]["tier"] == "GOLD"]
gold = [g["card"] for g in groups if g["card"]["tier"] == "GOLD"]
# decision 0048: provisional GOLD = newest package SILVER only on A1, NFPP at the GOLD level, no imaging contrast curve used
_cc = dict(db.execute("SELECT signal_id, json_extract(deep,'$.contrast_curve') FROM reviews WHERE deep IS NOT NULL").fetchall())
prov = [dict(tic=g["tic"], period=g["period"], card=g["card"], dups=[]) for g in groups
        if g["card"]["tier"] == "SILVER" and g["card"]["short_of_gold"] == ["A1"] and (g["card"]["evidence"].get("nfpp") is not None
        and g["card"]["evidence"]["nfpp"] < 0.001) and not _cc.get(g["card"]["signal_id"])]
prov.sort(key=lambda p: p["period"])
planets.sort(key=lambda p: p["period"])


def fresh_look(tic, ra, dec):
    out = {}
    try:
        j = requests.get(f"https://exofop.ipac.caltech.edu/tess/target.php?id={tic}&json", timeout=60).json()
        b = j.get("basic_info", {}) or {}
        out["exofop_confirmed"] = b.get("confirmed_planets")
        out["exofop_tois"] = [{k: t.get(k) for k in ("toi", "period", "disp_tfop", "disp_tess")} for t in j.get("tois", []) or []]
        out["exofop_ctois"] = [{k: t.get(k) for k in ("ctoi", "period", "user_disp")} for t in j.get("ctois", []) or []]
        out["exofop_obs"] = {s: len(j.get(s) or []) for s in ("imaging", "spectroscopy", "time_series", "obs_notes")}
        out["contamination"] = b.get("tic_contamination_ratio")
    except Exception as e:
        out["exofop_error"] = repr(e)[:200]
    try:
        dr = 0.00278; dra = dr / max(math.cos(math.radians(dec)), 0.01)
        q = (f"select pl_name,pl_orbper from pscomppars where ra between {ra-dra} and {ra+dra} and dec between {dec-dr} and {dec+dr}")
        t = requests.get("https://exoplanetarchive.ipac.caltech.edu/TAP/sync", params=dict(query=q, format="csv"), timeout=120).text
        out["archive_rows"] = [l for l in t.strip().splitlines()[1:] if l]
    except Exception as e:
        out["archive_error"] = repr(e)[:200]
    out["utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    return out


def ffi_rows(tic, sids):
    q = f"select signal_id,verdict,offset_arcsec,quality,n_sectors,detail,utc,run_id from ffi_diff where tic=? order by id desc"
    rows = [r for r in db.execute(q, (tic,)) if r[0] in sids]
    return rows


lines = [f"# Vic GOLD dossier, {NOW:%Y-%m-%d %H:%M} UTC",
         "",
         "**For operator review only. Nothing in this folder has been sent, posted or published.**",
         "Tiers: decision 0008 criteria (unchanged); A2 may come from the full-frame difference image (decision 0042, release 65e025e).",
         f"Scorecards: state/evidence/scorecards.json scored {sc['utc']}.", "",
         "| # | TIC | Period (d) | Rp (Re) | SNR | FAP | FPP / NFPP | A2 source | Prior reports (fresh) | Next transit (UTC) | Packages |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
detail = []
summary = []
plines = ["", "## Provisional GOLD (decision 0048): caveat", "",
          "Every check is at the GOLD level except A1: TRICERATOPS gives \"likely planet\" (FPP under 0.5, NFPP under 0.001, the GOLD NFPP "
          "level) but FPP is above the 0.015 validation level. No high-resolution imaging of these stars exists (ExoFOP checked "
          "2026-12-21), and imaging is what normally brings FPP below 0.015. **Not validated planets: a reviewer must see this caveat.** "
          "They are reported now rather than held for imaging that may never come.", "",
          "| # | TIC | Period (d) | Rp (Re) | SNR | FAP | FPP / NFPP | A2 source | Prior reports (fresh) | Next transit (UTC) | Packages |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
for i, p, isprov in [(i, p, False) for i, p in enumerate(planets, 1)] + [(f"P{i}", p, True) for i, p in enumerate(prov, 1)]:
    c = p["card"]; e = c["evidence"]; tic = c["tic"]; sid = c["signal_id"]
    pkg = ROOT / "outbox" / f"TIC{tic}_s{sid}"
    man = json.load(open(pkg / "manifest.json")) if (pkg / "manifest.json").exists() else {}
    fit = json.loads(db.execute("select fit from reviews where signal_id=?", (sid,)).fetchone()[0])
    sp = db.execute("select gaia,gmag,ruwe,teff,contratio from star_props where tic=?", (tic,)).fetchone()
    look = fresh_look(tic, fit["ra"], fit["dec"])
    ffi = ffi_rows(tic, [sid] + p["dups"])
    a2src = "2-min difference image" if e.get("diff_sigma") is not None else "full-frame (0042)"
    prior = []
    if look.get("exofop_tois"): prior.append(f"{','.join(str(t['toi']) for t in look['exofop_tois'])} on star at another period (masked; see notes)")
    if look.get("exofop_ctois"): prior.append(f"CTOI {','.join(str(t['ctoi']) for t in look['exofop_ctois'])}")
    if look.get("archive_rows"): prior.append(f"archive: {'; '.join(look['archive_rows'])}")
    if "exofop_error" in look or "archive_error" in look: prior.append("LOOKUP ERROR")
    prior_s = "; ".join(prior) or "none"
    nt = [t for t in man.get("next_transits", []) if t["mid_utc"] >= NOW.strftime("%Y-%m-%d %H:%M")]
    nxt = f"{nt[0]['mid_utc']} ±{nt[0]['err_min']:.0f} min" if nt else "recompute (list expired)"
    (plines if isprov else lines).append(f"| {i} | {tic} | {c['period']:.4f} | {e['rp']:.2f} | {e['snr']:.1f} | {e['fap']} | {e['fpp']} / {e['nfpp']:.1e} | {a2src} | "
                 f"{prior_s} | {nxt} | {sid}" + (f" (+{', '.join(map(str, p['dups']))})" if p["dups"] else "") + " |")
    summary.append(dict(tic=tic, signal_id=sid, duplicates=p["dups"], period=c["period"], rp=e["rp"], evidence=e,
                        results=c["results"], fresh_look=look, a2_source=a2src, package=str(pkg), next_transits=nt[:4], provisional=isprov))

    d = [f"## {i}. TIC {tic}, P = {c['period']:.5f} d, Rp = {e['rp']:.2f} Re" + (" (PROVISIONAL GOLD, decision 0048)" if isprov else ""), ""]
    if isprov: d.append(f"- **Caveat: provisional.** A1 is the only check short of GOLD: FPP {e['fpp']} > 0.015 (NFPP {e['nfpp']:.1e} is at the GOLD level). "
                        "No high-resolution imaging exists for this star; a contrast curve is the expected way to settle it.")
    d.append(f"- Star: Gaia DR3 {sp[0] if sp else '?'}, G {sp[1] if sp else '?'}, RUWE {sp[2] if sp else '?'}, Teff {sp[3] if sp else '?'} K, "
             f"TIC contamination {look.get('contamination')}; RA {fit['ra']:.5f} Dec {fit['dec']:.5f}")
    d.append(f"- Depth {fit.get('depth_ppm', 0):.0f} ppm; transits {e['n_tr']}, positive {e['pos_frac']:.0%}, largest single share {e['max_share']:.2f}")
    d.append(f"- Detection: SNR {e['snr']:.1f}, {e['snr_over_floor']:.2f}x the inverted-curve floor, halves min SNR {e['min_half_snr']:.1f}, "
             f"D3 FAP {e['fap']} (400 nulls: the floor of the test)")
    d.append(f"- Shape: odd/even {e['odd_even']:.2f} sigma, secondary {e['secondary']:.2f} sigma, SAP/PDC {e['sap_ratio']:.2f}, "
             f"sector depth consistency p = {e['sector_p']:.2f}")
    d.append(f"- TRICERATOPS FPP {e['fpp']}, NFPP {e['nfpp']:.1e}")
    if e.get("diff_sigma") is not None:
        d.append(f"- A2: 2-min difference image offset {e['diff_sigma']:.2f} sigma, peak on target, WCS position")
    else:
        d.append("- A2: 2-min difference image could not decide; full-frame difference image ON_TARGET (decision 0042 rule)")
    for r in ffi[:3]:
        f1 = lambda v, n=1: "?" if v is None else f"{v:.{n}f}"
        d.append(f"  - full-frame {r[1]}, offset {f1(r[2])}\", quality {f1(r[3], 2)}, {r[4]} sectors ({r[6]}, run {r[7]})")
    d.append(f"- Fresh look {look['utc']}: ExoFOP confirmed planets {look.get('exofop_confirmed')}, TOIs {look.get('exofop_tois')}, "
             f"CTOIs {look.get('exofop_ctois')}, follow-up on file {look.get('exofop_obs')}; archive within 10\": {look.get('archive_rows')}")
    import csv
    for t in csv.reader(open(ROOT / "state/toi.csv")):
        if t[0] == str(tic):
            r = c["period"] / float(t[4])
            d.append(f"- **Other object on this star: TOI {t[1]} ({t[2]}), P = {float(t[4]):.4f} d, {float(t[7]):.0f} ppm.** It was masked "
                     f"before the search; our period is {r:.4f}x its period (not a 1/5..5 alias). This is a candidate second planet in a TOI "
                     f"system; ExoFOP holds {look.get('exofop_obs', {}).get('imaging')} imaging and {look.get('exofop_obs', {}).get('time_series')} "
                     "time-series files for the star: a contrast curve there could tighten TRICERATOPS (tools/get_contrast.py), and the "
                     "follow-up light curves may cover our transits.")
    for k in ("exofop_error", "archive_error"):
        if k in look: d.append(f"- **{k}: {look[k]}** (recheck before any report)")
    d.append(f"- Package: outbox/TIC{tic}_s{sid} ({man.get('status')}), zip sha256 {man.get('zip_sha256', '?')[:16]}…")
    if e.get("diff_sigma") is None:
        d.append("  - Note: the package's REPORT/RNAAS text predates 0042 and still says the difference image was inconclusive; "
                 "rebuild its text before any use.")
    d.append("- Next transits (UTC): " + ("; ".join(f"{t['mid_utc']} ±{t['err_min']:.0f} min" for t in nt[:4]) or "none listed; recompute"))
    d.append("")
    detail += d

lines += ["", "What the operator decides per planet: approve for outside report (ExoFOP/collaborator), hold, or ask for more checks.",
          "Open items that do not block GOLD but a reviewer will ask about: ground photometry at the next transits, high-resolution imaging "
          "(TRICERATOPS ran without a contrast curve unless stated), and the package texts noted below.", ""]
(OUT / "GOLD_DOSSIER.md").write_text("\n".join(lines + plines + [""] + detail))
(OUT / "gold_dossier.json").write_text(json.dumps(dict(utc=NOW.isoformat(), scorecards_utc=sc["utc"], planets=summary), indent=1, default=str))
keep = {f"TIC{p['tic']}_VETTING_SUMMARY.pdf" for p in summary}
for f in OUT.glob("TIC*_VETTING_SUMMARY.pdf"):          # a planet that left the list leaves no stale copy behind
    if f.name not in keep: f.unlink()
for p in summary:
    for n in ("VETTING_SUMMARY.pdf",):
        s = pathlib.Path(p["package"]) / n
        if s.exists(): shutil.copy(s, OUT / f"TIC{p['tic']}_{n}")
print(OUT); print("\n".join(lines[:6 + len(planets) + 2] + plines))
