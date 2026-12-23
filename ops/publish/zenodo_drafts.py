"""Build Zenodo upload folders for GOLD planets (nothing is sent: a person or Windows Claude uploads, R Carter publishes).

Usage: python zenodo_drafts.py OUTDIR TIC [TIC ...]
Reads the latest GOLD dossier, scorecards, ffi_diff and archive_check; writes per planet a fresh zip (package files minus
internal ones, plus an up-to-date addendum), zenodo_metadata.json and ZENODO_FORM.md."""
import sys; sys.path.insert(0, "/opt/vic/current")
import json, pathlib, sqlite3, zipfile, hashlib, re, datetime

DATA = pathlib.Path("/var/lib/vic")
OUT = pathlib.Path(sys.argv[1]); WANT = [int(x) for x in sys.argv[2:]]
TODAY = datetime.datetime.utcnow().date().isoformat()
import os; RELEASE = os.path.basename(os.path.realpath("/opt/vic/current"))[:7]
SKIP = {"EMAIL_DRAFT.txt", "manifest.json", "SHA256SUMS.txt"}          # internal: never uploaded
CAVEATS = {   # per planet, from the 2026-12-22 ranking (most to least proven)
    29778632: ["A second, weaker signal at 16.84 d on the same star is not part of this record (it does not yet meet every check)."],
    306990399: ["Light from nearby stars contributes about 9% of the flux in the aperture.",
                "Only 18 transits.",
                "The star's known candidate TOI 5034.01 (8.70 d) is itself a planet candidate, not a confirmed planet; its transits were masked before this search."],
    353855214: ["Odd/even transit depth difference 2.1 sigma (limit 3).", "TRICERATOPS FPP 0.0086, more than half the 0.015 validation limit."],
    150029903: ["Only 13 transits.", "At about 6.8 Earth radii it is large; large candidates are more often eclipsing binaries in disguise."],
    233171940: ["Weakest signal of the set: SNR 10.6 (limit 10), 1.67x the inverted-light-curve noise floor (limit 1.5x).",
                "Its secondary-eclipse dip is the closest of the set to unusual, though consistent with its noise (check S5 false-alarm probability 0.11; the limit is 0.05)."],
    230227930: ["Weak signal: SNR 10.9 (limit 10).", "NFPP 0.0003 (limit 0.001).", "Light from nearby stars contributes about 7% of the flux."],
    21031853: ["A later re-detection of the same 11.73 d signal (20 Dec 2026) was re-checked independently with the false-positive test: FPP 0.0023, NFPP 5e-8, consistent with this record.",
               "No high-resolution imaging; a close companion star cannot be excluded."],
    470268692: ["Fewest transits of the set (9).", "TRICERATOPS FPP 0.0106, close to the 0.015 validation limit.", "Odd/even transit depth difference 2.1 sigma (limit 3)."],
}
COMMON = ["This is a planet candidate, not a validated or confirmed planet: there is no mass measurement and no spectroscopy.",
          "Radius depends on the catalogued stellar radius; a different stellar radius scales it in proportion.",
          ]

def sha(b): return hashlib.sha256(b).hexdigest()

def main():
    dos = json.load(open(sorted((DATA / "outbox").glob("GOLD_DOSSIER_*"))[-1] / "gold_dossier.json"))
    cards = {c["signal_id"]: c for c in json.load(open(DATA / "state/evidence/scorecards.json"))["cards"]}
    crit = json.load(open(DATA / "state/evidence/scorecards.json"))["criteria"]
    global NCHK; NCHK = len(crit) + (0 if "S5" in dict(crit) else 1)
    arch = json.load(open(DATA / "state/archive_check.json"))
    db = sqlite3.connect(f"file:{DATA}/state/vic.db?mode=ro", uri=True)
    OUT.mkdir(parents=True, exist_ok=True); rows = []
    for p in dos["planets"]:
        tic = p["tic"]
        if tic not in WANT or p.get("provisional"): continue
        pkg = pathlib.Path(p["package"]); f = json.load(open(pkg / "evidence/fit.json")); card = cards[p["signal_id"]]
        assert card["tier"] == "GOLD", (tic, card["tier"])
        e = p["evidence"]
        ffi = db.execute("select verdict, quality, n_sectors, offset_arcsec, utc from ffi_diff where signal_id=? and source='signal' "
                         "order by id desc limit 1", (p["signal_id"],)).fetchone()
        ffi_detail = db.execute("select detail from ffi_diff where signal_id=? and source='signal' order by id desc limit 1",
                                (p["signal_id"],)).fetchone()
        a = [x for x in (arch if isinstance(arch, list) else arch.get("rows", [])) if x.get("tic") == tic]
        a = a[-1] if a else {}
        d = OUT / f"TIC{tic}"; d.mkdir(exist_ok=True)
        cc = None
        if tic == 306990399:
            cc = json.load(open("~/autodraft-root/candidates/TIC306990399_782/triceratops_fpp_cc832.json"))
        nt = p["next_transits"]
        lines = [f"# Addendum {TODAY}: evidence status of the TIC {tic} candidate", "",
                 f"This addendum supersedes any line in the older files of this package that differs from it (in particular, an older",
                 f"'difference image: inconclusive' line, written before the full-frame difference-image check existed).", "",
                 f"Pipeline release {RELEASE}. Evidence standard: {NCHK} checks; this candidate passes all {NCHK}.", "",
                 "| Check | Value | Result |", "|---|---|---|"]
        val = {"D1": e["snr"], "D2": e["snr_over_floor"], "D3": e["fap"], "C1": e["n_tr"], "C2": e["pos_frac"], "C3": e["max_share"],
               "C4": e["min_half_snr"], "C5": e["sector_p"], "S1": e["odd_even"], "S2": e["secondary"], "S3": e["sap_ratio"],
               "S4": e["rp"], "A1": f"FPP {e['fpp']}, NFPP {e['nfpp']}", "A2": f"{ffi[0]} (quality {ffi[1]:.2f}, {ffi[2]} sectors, offset {ffi[3]:.1f} arcsec)" if ffi else p["a2_source"],
               "S5": e.get("sec_fap"), "S6": e.get("ruwe"), "K1": "no prior report found (ExoFOP and NASA Exoplanet Archive)", "K2": "not in eclipsing-binary catalogues checked"}
        for k, what in crit:
            v = val.get(k); v = f"{v:.4g}" if isinstance(v, float) else v
            lines.append(f"| {k} {what.split(': validated level')[0]} | {v} | {'pass' if card['results'].get(k) == 'gold' else card['results'].get(k)} |")
        sj = json.load(open(DATA / "state/secondary" / f"TIC{tic}_P{round(p['period'], 4):.4f}.json"))
        assert sj["n_null"] >= 1000 and sj["fap"] >= 0.05, (tic, sj["fap"])
        s5 = (f"Secondary eclipse (check S5): the deepest dip between phases 0.25 and 0.75 is {sj['s_obs']:.2f} sigma with the "
              f"transits masked; this star's own noise gives a median of {sj['null_median']:.2f} sigma for the same search (1000 wrong-period folds), "
              f"and {sj['n_exceed']} of 1000 are as deep (false-alarm probability {sj['fap']:.2f}): consistent with noise, no sign of an eclipsing binary.")
        if "S5" not in dict(crit): lines += [f"| S5 secondary-eclipse false-alarm probability vs the star's own noise | {sj['fap']:.3f} | pass |"]
        lines += ["", s5]
        lines += ["", "Difference image: " + (f"full-frame (TESScut) difference images over {ffi[2]} sectors put the transit source on the target "
                  f"(verdict {ffi[0]}, quality {ffi[1]:.2f}; measured {ffi[4]})." if ffi else p["a2_source"])]
        if p["a2_source"].startswith("2-min"): lines.append(f"The SPOC 2-min difference image also agrees (offset {e['diff_sigma']} sigma).")
        if cc: lines += ["", f"High-resolution imaging: with the public Gemini speckle contrast curve for this star (ExoFOP, 2023-05-27), "
                         f"TRICERATOPS gives FPP {cc['FPP_mean']:.4f}, NFPP {cc['NFPP_mean']:.1e} (file triceratops_fpp_contrast_curve_gemini.json)."]
        assert a and not any(h.get("same_period") for h in a.get("archive", [])), (tic, "NASA archive same-period match")
        when = datetime.datetime.utcfromtimestamp((DATA / "state/archive_check.json").stat().st_mtime).strftime("%Y-%m-%d %H:%M UTC")
        from vic.deep import exofop, prior_reports
        from vic.known import alias
        j, notes, flags, params = exofop(tic)                      # fresh ExoFOP look right before packaging
        hits = [q.get("name") for q in params if q.get("per") and alias(p["period"], float(q["per"]), tol=0.003) is not None]
        pr = prior_reports(j)
        if hits or flags: raise SystemExit(f"TIC {tic}: ExoFOP now lists {hits} {flags} {notes[:200]}: not packaged")
        xwhen = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
        lines += ["", f"Prior-report check: NASA Exoplanet Archive re-checked {when} (no planet at this period); ExoFOP re-checked {xwhen} "
                  f"(no TOI, CTOI or user report at this period{'; other objects: ' + ', '.join(sorted({q.get('name') or '?' for q in params})) if params else ''}).", "",
                  "## Caveats"] + [f"- {c}" for c in CAVEATS.get(tic, []) + COMMON]
        lines += ["", "## Next transits (UTC, mid-time +/- 1 sigma)"] + [f"- {t['mid_utc']} (+/- {t['err_min']:.0f} min), ingress {t['ingress_utc']}, egress {t['egress_utc']}" for t in nt]
        add = "\n".join(lines) + "\n"
        zname = f"TIC{tic}_candidate_package_{TODAY}.zip"; sums = []
        with zipfile.ZipFile(d / zname, "w", zipfile.ZIP_DEFLATED) as z:
            for fp in sorted(pkg.rglob("*")):
                if fp.is_dir() or fp.name in SKIP or fp.suffix == ".zip": continue
                b = fp.read_bytes(); rel = str(fp.relative_to(pkg)); z.writestr(rel, b); sums.append(f"{sha(b)}  {rel}")
            extra = {f"ADDENDUM_{TODAY}.md": add.encode()}
            if ffi_detail: extra["evidence/ffi_difference_image.json"] = json.dumps(json.loads(ffi_detail[0]), indent=1).encode()
            if cc: extra["evidence/triceratops_fpp_contrast_curve_gemini.json"] = json.dumps(cc, indent=1).encode()
            for rel, b in extra.items(): z.writestr(rel, b); sums.append(f"{sha(b)}  {rel}")
            z.writestr("SHA256SUMS.txt", "\n".join(sums) + "\n")
        # secret scan of everything that went into the zip
        with zipfile.ZipFile(d / zname) as z:
            for n in z.namelist():
                t = z.read(n).decode("latin-1")
                for pat in (r"zenodo_token", r"ACCESS_TOKEN", r"Bearer\s+\w{20,}", r"carter\.robert", r"\bpassword\b", r"BEGIN (RSA|OPENSSH) PRIVATE"):
                    if re.search(pat, t, re.I): raise SystemExit(f"SECRET SCAN: {pat} in {zname}:{n}")
        rp = f"{p['rp']:.1f}"
        title = f"Planet candidate on TIC {tic} (P = {p['period']:.4f} d, about {rp} Earth radii) from an independent search of public TESS data"
        rw = db.execute("select ruwe from star_props where tic=?", (tic,)).fetchone()
        ruwe = [f"Gaia RUWE is {rw[0]:.2f} (values above about 1.4 can indicate an unresolved binary): the star may be an unresolved double, in which case the planet radius would be larger than given here."] if rw and rw[0] and rw[0] > 1.4 else []
        cav = "".join(f"<li>{c}</li>" for c in ruwe + CAVEATS.get(tic, []) + COMMON)
        desc = (f"<p>A periodic transit-like signal on TIC {tic} found in public TESS light curves: period {f['period']:.6f} +/- {f['period_err']:.6f} d, "
                f"mid-transit {f['epoch_bjd']:.5f} +/- {f['epoch_err']:.5f} BJD_TDB, depth {f['depth_ppm']:.0f} +/- {f['depth_err_ppm']:.0f} ppm, "
                f"duration {f['duration_h']:.2f} h, radius about {rp} Earth radii if on the target. <b>It is a planet candidate, not a validated or confirmed planet.</b></p>"
                f"<p>It passes all {NCHK} checks of the search's evidence standard: detection SNR {e['snr']:.1f} "
                f"({e['snr_over_floor']:.2f}x the same search on the inverted light curve), false-alarm probability {e['fap']} from 400 scrambled and inverted copies, "
                f"{e['n_tr']} transits, odd/even {e['odd_even']:.1f} sigma, secondary {e['secondary']:.1f} sigma, "
                f"TRICERATOPS FPP {e['fpp']} / NFPP {e['nfpp']}"
                + (f" (with the public Gemini contrast curve: FPP {cc['FPP_mean']:.4f})" if cc else "")
                + f", secondary-eclipse false-alarm probability {sj['fap']:.2f} against the star's own noise, difference images on target, and no prior report on ExoFOP or the NASA Exoplanet Archive (checked {TODAY}).</p>"
                f"<p>Caveats:</p><ul>{cav}</ul>"
                f"<p>Next transits (UTC): " + "; ".join(f"{t['mid_utc']} (+/- {t['err_min']:.0f} min)" for t in nt) + ".</p>"
                f"<p>Files: one-page vetting summary (PDF), write-up, light curve and in-transit data, fit parameters, per-transit table, TRICERATOPS results, "
                f"difference-image results, predicted transits, ExoFOP candidate fields, every MAST input file with its SHA-256, and an addendum dated {TODAY} "
                f"with the current status of every check. Search pipeline release {RELEASE}.</p>"
                f"<p>This research uses data collected by the TESS mission, funded by NASA's Science Mission Directorate, obtained from MAST, "
                f"and makes use of ExoFOP-TESS and the NASA Exoplanet Archive. The search pipeline and this summary were built with help from an AI model "
                f"(Claude, Anthropic). Every number is reproducible from the public MAST files listed with their SHA-256 hashes.</p>")
        meta = {"metadata": {"title": title, "upload_type": "dataset", "description": desc,
                             "creators": [{"name": "Carter, R", "affiliation": "Independent researcher"}],
                             "keywords": ["TESS", "exoplanet", "transit", "planet candidate", f"TIC {tic}"],
                             "access_right": "open", "license": "cc-by-4.0", "version": TODAY,
                             "notes": "Planet candidate, not a validated or confirmed planet."}}
        json.dump(meta, open(d / "zenodo_metadata.json", "w"), indent=1)
        form = [f"# Zenodo form: TIC {tic}", "", f"File to upload: {zname} ({(d / zname).stat().st_size / 1e6:.2f} MB, SHA-256 {sha((d / zname).read_bytes())})", "",
                f"- Resource type: Dataset", f"- Title: {title}", "- Creators: Carter, R (affiliation: Independent researcher)",
                "- Licence: Creative Commons Attribution 4.0 International (CC BY 4.0)", "- Access: Open",
                f"- Version: {TODAY}", "- Keywords: " + ", ".join(meta["metadata"]["keywords"]),
                "- Additional notes: Planet candidate, not a validated or confirmed planet.", "", "## Description (paste as is; the editor accepts this HTML)", "", desc, ""]
        (d / "ZENODO_FORM.md").write_text("\n".join(form))
        rows.append((tic, p["period"], rp, zname))
        print(f"TIC {tic}: {zname} ok")
    missing = set(WANT) - {r[0] for r in rows}
    if missing: raise SystemExit(f"not built (not GOLD in latest dossier?): {sorted(missing)}")

main()
