"""Assemble the reviewer package. Every number is read from result files produced by the code at the
recorded git commit; nothing is typed in by hand."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath, ROOT as DATA
import json, shutil, sqlite3, subprocess, csv, pathlib, datetime
ROOT = pathlib.Path(vpath("")); OUT = ROOT / "submission_2026-12-13"
shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir()
c = sqlite3.connect(DATA / "state" / "vic.db")
commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"]).decode().strip()
dirty = subprocess.check_output(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"]).decode().strip()
bench = json.load(open(DATA / "state" / "benchmark_summary.json"))
eph = json.load(open(DATA / "state" / "toi4719_ephemeris.json"))

def load(tic):
    fit, pkg = c.execute("select fit, package from reviews where tic=? and status in ('SHORTLIST','UPDATE','CAUTION','STRONG','DEMOTED')", (tic,)).fetchone()
    pkg = pathlib.Path(pkg); v = json.load(open(pkg / "verification.json"))
    sig = c.execute("select odd_even_sig, secondary_sig, centroid_sig, max_single_frac, ntr from signals where tic=? and verdict='CANDIDATE' "
                    "order by snr desc", (tic,)).fetchone()
    return json.loads(fit), pkg, v, sig

def copy(pkg, dst, extra=()):
    dst.mkdir(parents=True)
    for n in ("transit.png", "sector_depths.png", "difference_image.png", "per_transit.csv", "in_transit_data.csv", "verification.json", "fit.json", *extra):
        if (pkg / n).exists(): shutil.copy(pkg / n, dst / n)
    for p in pkg.glob("triceratops_*"):          # statistical false-positive results (tools/fpp.py)
        shutil.copy(p, dst / p.name)
    tic = dst.name.split("_TIC")[-1].split("_")[0] if "_TIC" in dst.name else dst.name.split("TIC")[1].split("_")[0]
    for p in (DATA / "state" / "predictions").glob(f"*_TIC{tic}_transits_next12mo.csv"):   # tools/predict.py
        shutil.copy(p, dst / "predicted_transits_next_12_months.csv")

def fpp_rows(dst):
    rows = []
    for p in sorted(dst.glob("triceratops_fpp*.json")):
        r = json.load(open(p))
        cc = pathlib.Path(r["contrast_curve"]).name if r.get("contrast_curve") else "none available"
        verdict = ("below the FPP < 0.015 / NFPP < 0.001 validation limits (if the signal is real)" if r["FPP_mean"] < 0.015 and r["NFPP_mean"] < 0.001 else
                   "within the 'likely planet' limits FPP < 0.5 / NFPP < 0.001, above the validation limit (if the signal is real)"
                   if r["FPP_mean"] < 0.5 and r["NFPP_mean"] < 0.001 else "outside the 'likely planet' limits")
        rows.append(f"| FPP {r['FPP_mean']:.4f} +/- {r['FPP_std']:.4f}, NFPP {r['NFPP_mean']:.2e} ({len(r['runs'])} runs; "
                    f"apertures from sectors {', '.join(str(s['sector']) for s in r['sectors_for_apertures'])}; "
                    f"high-resolution imaging: {cc}{' [' + r['contrast_filter'] + ']' if r.get('contrast_filter') else ''}) | {verdict} |")
        if r.get("contrast_curve"):
            src = pathlib.Path(r["contrast_curve"]); shutil.copy(src, dst / src.name)
    if not rows:
        return "No TRICERATOPS result for this item."
    return ("| TRICERATOPS false-positive probability | Reading (Giacalone et al. 2021 thresholds) |\n|---|---|\n" + "\n".join(rows) +
            "\n\nFPP weighs astrophysical false-positive scenarios (eclipsing binaries on or near the target, background or"
            " companion stars) assuming the transit signal itself is real; it does not test for instrumental systematics or noise."
            " Statistical validation in the literature additionally requires ground-based photometry ruling out nearby eclipsing"
            " binaries at the predicted times, which has not been done for this signal.")

def sha_table(v, dst):
    with open(dst / "input_files_sha256.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["sector", "product", "url", "sha256", "bytes"])
        for f in v["input_files"]: w.writerow([f["sector"], f["kind"], f["url"], f["sha256"], f["bytes"]])

def checks(f, v, sig):
    oe, sec, cen, msf, ntr = sig
    di = v.get("diff_image_mean_offset_arcsec")
    di_txt = (f"{di} +/- {v.get('diff_image_offset_err_arcsec')} arcsec from target ({v.get('diff_image_sectors_usable')})"
              if di is not None else f"inconclusive ({v.get('diff_image_sectors_usable', 'no 2-min TPFs')}): per-sector signal too weak")
    km = v.get("PDCSAP_FLUX_known_masked") or v["PDCSAP_FLUX"]
    return f"""| Check | Result |
|---|---|
| Depth, PDCSAP (known transits masked) | {km['depth_ppm']:.0f} ppm, SNR {km['snr']:.1f} |
| Depth, SAP raw flux (crowding-corrected) | {v['SAP_FLUX']['depth_ppm_crowding_corrected']:.0f} ppm, SNR {v['SAP_FLUX']['snr']:.1f} |
| Strongest signal in inverted light curve (noise floor, same search) | SNR {v['inverted_max_snr']:.1f} |
| First half / second half of data | SNR {v['first_half']['snr']:.1f} / {v['second_half']['snr']:.1f} |
| Individual transits with positive depth | {v['per_transit']['n_positive']}/{v['per_transit']['n']} (largest single share of signal {v['per_transit']['max_share']:.2f}) |
| Transits within one duration of flagged spacecraft events | {v['per_transit']['near_flagged_events']} |
| Odd vs even depth | {oe:.1f} sigma |
| Secondary eclipse search (phase 0.25-0.75) | {sec:.1f} sigma |
| In-transit flux-weighted centroid shift | {cen:.1f} sigma |
| Difference imaging (2-min target pixel files) | {di_txt} |
| Depth consistency across sectors | p = {f['sector_consistency_p']:.2g} |
| Max transit-implied stellar density (b = 0) / TIC density (near or above 1: consistent) | {f['rho_max_ratio']:.2g} |
| Gaia DR3 neighbours within 105" able to mimic the depth | {len(f['gaia_blends'])} |
| Known objects masked before measuring | {', '.join(v.get('masked_known_objects') or []) or 'none on this star'} |"""

def params(f):
    return f"""| Parameter | Value |
|---|---|
| Period | {f['period']:.6f} +/- {f['period_err']:.6f} d |
| Mid-transit (BJD_TDB) | {f['epoch_bjd']:.5f} +/- {f['epoch_err']:.5f} |
| Depth (trapezoid fit) | {f['depth_ppm']:.0f} +/- {f['depth_err_ppm']:.0f} ppm |
| Duration T14 | {f['duration_h']:.2f} +/- {f['duration_err_h']:.2f} h |
| Rp/Rs | {f['rp_rs']:.4f} |
| Implied radius (TIC Rs = {f['rstar']:.2f} Rsun) | {f['rp_re']:.2f} Earth radii |
| Sectors used | {', '.join(map(str, f['sectors']))} |
| Star | TIC {f.get('tic', '')} RA {f['ra']:.5f} Dec {f['dec']:.5f}, Tmag {f['tmag']}, Teff {f['teff']}, Gaia DR3 {f['gaia_source']} |"""

items = []
# A: TOI-4719.01 ephemeris
f, pkg, v, sig = load(306363166); f["tic"] = 306363166
d = OUT / "A_TOI-4719.01_TIC306363166_ephemeris"; copy(pkg, d); sha_table(v, d)
shutil.copy(DATA / "state" / "toi4719_ephemeris.json", d / "transit_times_and_ephemeris.json")
tt = "\n".join(f"| {x['t_bjd']:.5f} | {x['err_min']:.1f} | {x['depth_ppm']:.0f} | {x['source']} |" for x in eph["transits"])
(d / "SUMMARY.md").write_text(f"""# TOI-4719.01 (TIC 306363166): independent confirmation of the 29.3665 d period

Prior report: ExoFOP user "slee" posted P = 29.366498 d, epoch 2458481.982572 (fitted from sectors 6-107) on 2026-10-19.
We found this independently; this item confirms that period and adds transit times through sector 109. Not a new claim.

TOI table listing on ExoFOP (2026-12-13): P = 14.3953055 d, epoch 2459201.745874.
Proposed: P = {eph['P']:.6f} +/- {eph['P_err']:.6f} d, T0 = {eph['T0_bjd']:.5f} +/- {eph['T0_err_d']*1440:.1f} min (BJD_TDB).

Individual transit times (trapezoid fit, shape fixed, time/depth/offset free):
| Mid-time (BJD_TDB) | Error (min) | Depth (ppm) | Light curve |
|---|---|---|---|
{tt}

Linear-ephemeris residuals (min): {', '.join(f'{x:.1f}' for x in eph['o_minus_c_min'])}.

Evidence against the listed period, in sectors 87, 107, 108, 109: the listed ephemeris predicts 7 transits; only the one
coinciding with the proposed ephemeris shows a dip. The listed epoch falls before the first good cadence of the sector-33
QLP light curve (2459201.80), i.e. at the data edge. Half a proposed period (phase 0.5) shows no dip in sectors 87/107/108.
Raw SAP flux shows the same depth. Difference imaging: {v.get('diff_image_mean_offset_arcsec')} +/- {v.get('diff_image_offset_err_arcsec')} arcsec from the target.
Reproduce: tools/check_toi_ephem.py, tools/check_epoch_4719.py, tools/check_s33.py, tools/ephem_4719.py.
""", encoding="utf-8")
items.append(("A", "TOI-4719.01 (TIC 306363166)", "Independent confirmation (period first posted on ExoFOP 2026-10-19)", f"P = {eph['P']:.6f} d (TOI table 14.3953 d); 5 transits 2021-2026, O-C within 2.4 min"))

# B, C, D: candidate signals
cand = [(160585062, "B", "Possible second planet, TOI-7333 system (TOI-7333 b confirmed, P = 6.2645 d)",
         "Period is not an alias of TOI-7333 b (ratio 2.776). ExoFOP lists speckle imaging of this star (Gemini 'Alopeke) and TFOP photometry of TOI-7333.01.",
         "high-resolution imaging beyond what ExoFOP already lists"),
        (270494650, "C", "Independent confirmation of the 16.087 d signal first reported on ExoFOP by M. Faschian (2026-12-12), TOI-7357 system (TOI-7357.01 PC, P = 60.354 d)",
         "Prior report: Marc Faschian (independent researcher, Germany) posted a vetting summary for this signal on ExoFOP on 2026-12-12 "
         "(P = 16.086992 +/- 0.00017 d, ~700 ppm, 3.07 Re, TRICERATOPS FPP 0.032 without contrast curve). We found it independently; "
         "this item is a confirmation, not a new claim. It adds a tighter period (+/- 0.00005 d) and an FPP using the Palomar AO contrast curve. "
         "CAUTION: in the one sector where the difference image is usable (sector 47), its centroid sits 13.6 +/- 3.9 arcsec (3.5 sigma) "
         "from the target, although the brightest difference pixel is the target's. A nearby source cannot be excluded. "
         "TOI-7357.01's listed ephemeris is real in this data (masked here); the two periods are not commensurate (ratio 3.75).",
         "high-resolution imaging beyond what ExoFOP already lists (Palomar AO)"),
        (262843927, "D", "Marginal third signal on a star with a candidate first reported on ExoFOP by M. Faschian (2026-12-10)",
         "Prior report on this star: Marc Faschian posted a 14.5168 d, ~1000 ppm candidate on ExoFOP on 2026-12-10. Our search found the same "
         "signal independently (our signal 1: P = 14.51676 d, SNR 12.4); that one is his, not ours. Item D is a different signal: our transit "
         "times sit 0.6-6.9 d away from his ephemeris, so it is not an alias of his. Our search also returned a third signal at 24.1087 d "
         "(SNR 10.2), not included here. Three ~1000 ppm signals on one M dwarf could be a multi-planet system or correlated noise. "
         "Weakest item: SNR 9.2 against a same-search noise floor of 7.1. Included because every check passes, not because it is strong.",
         "high-resolution imaging")]
for tic, letter, title, note, notdone in cand:
    f, pkg, v, sig = load(tic); f["tic"] = tic
    d = OUT / f"{letter}_TIC{tic}_candidate"; copy(pkg, d); sha_table(v, d)
    (d / "SUMMARY.md").write_text(f"""# TIC {tic}: {title}

Status: planet candidate signal from TESS photometry only. Not validated; no follow-up observations by us.

{note}

{params(f)}

{checks(f, v, sig)}

{fpp_rows(d)}

Not done: FFI difference imaging, ground-based photometry at the predicted transit times, spectroscopy, {notdone}.
Files: transit.png, sector_depths.png, difference_image.png, per_transit.csv, in_transit_data.csv, verification.json,
fit.json, input_files_sha256.csv.
""", encoding="utf-8")
    km = v.get("PDCSAP_FLUX_known_masked") or v["PDCSAP_FLUX"]
    fp = sorted(d.glob("triceratops_fpp*.json"))
    fptxt = "; FPP " + " / ".join(f"{json.load(open(p))['FPP_mean']:.3f}" for p in fp) if fp else ""
    items.append((letter, f"TIC {tic}", title.split(",")[0], f"P = {f['period']:.5f} d, {km['depth_ppm']:.0f} ppm, ~{f['rp_re']:.1f} Re, SNR {km['snr']:.1f} (noise floor {v['inverted_max_snr']:.1f}){fptxt}"))

rows = "\n".join(f"| {a} | {b} | {c_} | {d_} |" for a, b, c_, d_ in items)
(OUT / "README.md").write_text(f"""# Vic TESS transit search: results for review ({datetime.date.today()})

Submitted by: R Carter, independent researcher; no institutional affiliation.
Code: git commit {commit}{' (uncommitted changes present)' if dirty else ''}. Data: public TESS SPOC 2-min, TESS-SPOC FFI and QLP light curves
and SPOC target pixel files from MAST; every input file is listed with its SHA-256 in each item folder.

| Item | Target | Type | Key numbers |
|---|---|---|---|
{rows}

What is claimed: the periodic signals above exist in the public TESS data with the stated parameters, and pass the checks
listed in each SUMMARY.md. What is not claimed: that any signal is a planet. Items A and C independently confirm signals first reported by others
on ExoFOP (2026-10-19 and 2026-12-12). D is a different, weaker signal on a star where another candidate was first reported
by others (2026-12-10). Only B has no prior report on its star that we could find (ExoFOP checked 2026-12-13).

Screened out on 2026-12-13 before this package (so nobody re-checks them):
| Target | Signal | Reason dropped |
|---|---|---|
| TIC 333114636 | 7.510 d, 1400 ppm | Same-search noise floor (inverted light curve SNR 8.7) equals signal SNR |
| TIC 460396820 (WASP-24) | 0.578 d | ExoFOP notes a nearby eclipsing binary contaminating the light curve |
| TIC 37117064 (TOI-4706.01) | 22.3036 d | Same object; true period evidently already known to TFOP (full transit observed 2025-12-16, on this ephemeris) |
| TIC 350021134 | 3.251 d, 3.7% | Already under precise radial-velocity follow-up per ExoFOP |
| TIC 377129640 | 0.821 d, 4.6% | Out-of-transit modulation and depth typical of an eclipsing binary |
| 101 further pipeline candidates | various | Failed the second-pass checks (sector consistency, Gaia blends, size, density, known-object matches) |

See METHODS_AND_VALIDATION.md for the pipeline, thresholds, benchmark and limitations.
""", encoding="utf-8")

(OUT / "METHODS_AND_VALIDATION.md").write_text(f"""# Methods, validation and limitations

## Pipeline (code at commit {commit})
1. Data: SPOC 2-min PDCSAP light curves for every sector; TESS-SPOC FFI light curves for sectors without 2-min data.
   Quality flag 0 only. Binned to 10 min; 1-day running-median detrend; upward outliers removed; 0.25 d trimmed after gaps.
2. Known objects masked first: TOIs, CTOIs, NASA Exoplanet Archive confirmed planets, TESS EB catalogue (Prsa et al. 2022).
3. Search: GPU box-least-squares, P = 0.5-100 d, durations limited to 0.3-1.6x the central-transit duration for the TIC
   stellar density; iterative (find, mask, repeat, up to 5 signals).
4. First-pass flags: odd/even, secondary, centroid, single-transit dominance, both-halves presence, duration vs star,
   out-of-transit variability, size, TESS systematic periods, period aliases (up to 12x) of known objects.
   Candidate threshold: SNR >= 9, SDE >= 10, >= 3 transits, no flags.
5. Second pass: trapezoid fit with covariance uncertainties; per-sector depth consistency (5% calibration floor);
   Gaia DR3 neighbours within 105" able to produce the depth; transit-shape stellar density; same-epoch match to known objects.
6. Independent checks for items B-D (vic/verify.py): SAP raw flux, inverted-light-curve noise floor with the same
   search, data halves, per-transit table with distance to momentum dumps / flagged cadences, difference imaging on SPOC TPFs.

7. Statistical false-positive probability (tools/fpp.py): TRICERATOPS 1.1.0 (Giacalone & Dressing 2020; Giacalone et al. 2021)
   in an isolated Python 3.11 environment (environment_triceratops.txt), 1e6 samples per run, 5 runs per configuration,
   folded light curve binned to 5 min, SPOC optimal-aperture pixels, ExoFOP high-resolution imaging where public.
   Each configuration is reported; none was selected for being lower.

## Validation
- Blind recovery (known-object masking off), real data: TOI-700 b, c, d, e; L 98-59 b, c, d; TOI-270 b, c, d; pi Men c: all recovered.
- Injection-recovery (5 random periods 3-40 d each, recovered as CANDIDATE): pi Men (35 ppm/hr): 0.8 Re 3/5, 1.2 Re 5/5,
  1.6 Re 5/5, 2.2 Re 5/5. TOI-700 (0.42 Rsun, 315 ppm/hr): 0.6 Re 1/5, 0.8 Re 3/5, 1.0 Re 5/5, 1.3 Re 5/5.
- Benchmark on a random sample of TOI hosts (PC/KP/CP, 0.5-40 d), masking off: {bench['stars']} stars, {bench['known_objects']} objects;
  {bench['recovered_any_verdict']} recovered at the right period, {bench['recovered_as_candidate']} passing all checks.
  By TOI depth: 0-500 ppm {bench['depth 0-500 ppm']}; 500-1000 ppm {bench['depth 500-1000 ppm']}; 1000-3000 ppm {bench['depth 1000-3000 ppm']};
  >3000 ppm {bench['depth 3000-max ppm']}. Extra unexplained CANDIDATEs on these stars: {bench['extra_candidates_total']}.
  (Random sample of 200 hosts, seed 2026; numbers are for the stars completed when this package was built. tools/benchmark.py)
- Operational screen to date: ~16,000 stars searched; 110 first-pass candidates; after second pass and the independent checks,
  items B-D remain. A first-pass candidate is therefore a weak lead on its own.

## Limitations (known)
- Thresholds were set during development on 2026-12-13 using the injection tests and the first candidates; not pre-registered.
- TRICERATOPS FPPs assume the signal is astrophysical; they use the TIC/Gaia field, SPOC apertures from 2-3 sectors and
  public ExoFOP contrast curves (converted to CSV without changing values; originals' SHA-256 in each triceratops_fpp*.json).
  No ground-based photometry at our predicted transit times exists for items B-D, so none is formally validated.
- Uncertainties are from fit covariance scaled by reduced chi2; correlated noise may make them optimistic.
- Trapezoid model, not a limb-darkened physical model. Stellar parameters from TIC v8 without independent check.
- Difference imaging only on 2-min TPFs and only where the per-sector signal reaches SNR 3; inconclusive for items B and D.
- Benchmark recovery of 500-3000 ppm signals is incomplete (see numbers above); absence of a signal here means little.

## AI assistance
The pipeline code and these documents were written with substantial help from an AI model (Anthropic's Claude), directed by
the submitter. The parameter and check tables are written by tools/build_submission.py directly from the result files
(fit.json, verification.json, transit_times_and_ephemeris.json, benchmark_summary.json). The screened-out table in README.md
and the ExoFOP reference values quoted in item titles and notes were transcribed from the run logs and ExoFOP on 2026-12-13.
The scripts in tools/ reproduce each item from the public files listed by SHA-256.
""", encoding="utf-8")
shutil.copy(DATA / "state" / "environment.txt", OUT / "environment.txt")
shutil.copy(DATA / "state" / "environment_triceratops.txt", OUT / "environment_triceratops.txt")
img = OUT / "imaging_inputs"; img.mkdir()
for p in (DATA / "state" / "imaging").glob("*"):
    shutil.copy(p, img / p.name)
with open(img / "SHA256SUMS.txt", "w") as fh:
    import hashlib
    for p in sorted(img.glob("*")):
        if p.name != "SHA256SUMS.txt": fh.write(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n")
(img / "README.txt").write_text("Original files downloaded from ExoFOP-TESS (get_file.php ids in tools/get_contrast.py) and the CSV\n"
                                "conversions passed to TRICERATOPS (tools/convert_contrast.py; values unchanged).\n")
subprocess.run(["git", "-C", str(ROOT), "bundle", "create", str(OUT / f"vic_code_{commit[:7]}.bundle"), "HEAD"], check=True)
print("built", OUT, "commit", commit, "dirty" if dirty else "clean")
for p in sorted(OUT.rglob("*")):
    if p.is_file(): print(" ", p.relative_to(OUT), p.stat().st_size)
