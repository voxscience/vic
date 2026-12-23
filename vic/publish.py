"""Discovery outbox: every STRONG lead with no prior report becomes a ready-to-post package in outbox/.

Runs after deep checks in the hourly review. It NEVER sends, uploads or publishes anything:
- re-checks ExoFOP right before packaging (TOIs, CTOIs, user planet parameters, uploaded vetting summaries);
  any prior report -> status CHECK_PRIOR, no package;
- writes VETTING_SUMMARY.pdf (one-page summary + figures), exofop_ctoi_fields.csv, predicted_transits.csv,
  RNAAS_DRAFT.md, the full evidence files, SHA256SUMS.txt and one zip;
- if state/zenodo_token.txt exists, creates an UNPUBLISHED Zenodo draft with the zip
  attached; publishing it is a manual step;
- manifest.json status AWAITING_APPROVAL; outbox/INDEX.md lists everything waiting.
"""
import json, hashlib, shutil, zipfile, datetime, pathlib, re, traceback, requests, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from .config import ROOT, STATE, localize
from .db import connect, now
from .deep import exofop, prior_reports
from .known import alias

OUTBOX = ROOT / "outbox"
AUTHOR = dict(name="R Carter", email="", place="")
AI_NOTE = ("The search pipeline and this summary were built with help from an AI model (Claude, Anthropic). "
           "Every number is reproducible from the public MAST files listed with their SHA-256 hashes.")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def predicted(f, n=12):
    from astropy.time import Time
    from astropy.coordinates import SkyCoord, EarthLocation
    import astropy.units as u
    now_jd = Time.now().jd
    k0 = int(np.ceil((now_jd - f["epoch_bjd"]) / f["period"]))
    star = SkyCoord(f["ra"], f["dec"], unit="deg")
    geo = EarthLocation.from_geocentric(0, 0, 0, unit=u.m)
    rows = []
    for k in range(k0, k0 + n):
        bjd = f["epoch_bjd"] + k * f["period"]
        err_min = float(np.hypot(f["epoch_err"], k * f["period_err"]) * 1440)
        t = Time(bjd, format="jd", scale="tdb", location=geo)
        utc = (t - t.light_travel_time(star)).utc
        half = f["duration_h"] / 48
        rows.append(dict(epoch=k, mid_bjd_tdb=round(bjd, 5), mid_utc=utc.iso[:16], err_min=round(err_min, 1),
                         ingress_utc=(utc - half * u.day).iso[:16], egress_utc=(utc + half * u.day).iso[:16]))
    return rows

def fpp_lines(pkg):
    out = []
    for p in sorted(pkg.glob("triceratops_fpp*.json")):
        d = json.load(open(p))
        cc = p.stem.replace("triceratops_fpp", "").strip("_") or d.get("contrast_curve") or "no contrast curve"
        cc = re.sub(r"^.*cc_TIC\d+_", "", str(cc)).replace(".csv", "").replace("_sensitivity", "") + " contrast curve"
        out.append(f"FPP {d['FPP_mean']:.4f} +/- {d.get('FPP_std', float('nan')):.4f}, NFPP {d['NFPP_mean']:.1e} ({cc})")
    return out

def facts(tic, f, v, deep, pkg):
    km = v.get("PDCSAP_FLUX_known_masked") or v["PDCSAP_FLUX"]
    pt = v["per_transit"]
    rows = [
        ("Star", f"TIC {tic}, Gaia DR3 {f.get('gaia_source')}, RA {f['ra']:.5f} Dec {f['dec']:.5f}, Tmag {f.get('tmag')}, Teff {f.get('teff')} K, R* {f.get('rstar', float('nan')):.3f} Rsun"),
        ("Known objects on star", (", ".join(("TOI-" + k if re.match(r"^\d", k) else k) for k in str(f["known_on_star"]).split(",")) + " (transits masked before search)")
                                  if f.get("known_on_star") else "none"),
        ("Period", f"{f['period']:.6f} +/- {f['period_err']:.6f} d"),
        ("Mid-transit T0", f"{f['epoch_bjd']:.5f} +/- {f['epoch_err']:.5f} BJD_TDB"),
        ("Depth", f"{f['depth_ppm']:.0f} +/- {f['depth_err_ppm']:.0f} ppm"),
        ("Duration T14", f"{f['duration_h']:.2f} +/- {f['duration_err_h']:.2f} h"),
        ("Radius (TIC R*)", f"{f['rp_re']:.2f} Earth radii"),
        ("SNR / noise floor", f"{km['snr']:.1f} vs {v['inverted_max_snr']:.1f} (same search on the inverted light curve)"),
        ("Data halves", f"SNR {v['first_half']['snr']:.1f} / {v['second_half']['snr']:.1f}"),
        ("Individual transits", f"{pt['n_positive']}/{pt['n']} positive"),
        ("SAP flux", f"SNR {v['SAP_FLUX']['snr']:.1f}"),
        ("Difference image", f"{v['diff_image_mean_offset_arcsec']} +/- {v.get('diff_image_offset_err_arcsec')} arcsec from target"
                             if v.get("diff_image_mean_offset_arcsec") is not None else
                             "inconclusive: no sector with difference-image SNR >= 3 (signal too shallow per sector)"),
        ("Sectors", f"{len(f['sectors'])}: {' '.join(map(str, f['sectors']))}"),
    ] + [("TRICERATOPS", x) for x in fpp_lines(pkg)]
    return rows

def summary_pdf(path, tic, rows, pred, pkg):
    with PdfPages(path) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69)); fig.text(0.06, 0.96, f"TIC {tic}: candidate transit signal (TESS)", size=15, weight="bold")
        fig.text(0.06, 0.935, f"{AUTHOR['name']} (independent researcher) - {datetime.date.today()}", size=9)
        fig.text(0.06, 0.915, "Status: planet candidate from TESS photometry only. Not validated. Not a TOI or CTOI at time of writing.", size=9, color="darkred")
        y = 0.88
        import textwrap
        for k, val in rows:
            fig.text(0.06, y, k, size=8.5, weight="bold")
            for line in textwrap.wrap(val, 78) or [""]:
                fig.text(0.30, y, line, size=8.5); y -= 0.017
            y -= 0.004
        y -= 0.01; fig.text(0.06, y, "Next predicted transits (UTC, geocentric)", size=9, weight="bold"); y -= 0.02
        for r in pred[:6]:
            fig.text(0.06, y, f"{r['mid_utc']}  (+/- {r['err_min']:.0f} min)   ingress {r['ingress_utc'][11:]}  egress {r['egress_utc'][11:]}", size=8.5); y -= 0.018
        img = pkg / "transit.png"
        if img.exists():
            ax = fig.add_axes([0.06, 0.05, 0.88, max(0.1, y - 0.08)]); ax.imshow(plt.imread(img)); ax.axis("off")
        fig.text(0.06, 0.02, AI_NOTE, size=6.5, wrap=True)
        pdf.savefig(fig); plt.close(fig)
        imgs = [pkg / n for n in ("sector_depths.png", "difference_image.png") if (pkg / n).exists()]
        if imgs:
            fig = plt.figure(figsize=(8.27, 11.69))
            for i, p in enumerate(imgs):
                ax = fig.add_axes([0.05, 0.52 - 0.47 * i, 0.9, 0.44]); ax.imshow(plt.imread(p)); ax.axis("off"); ax.set_title(p.stem)
            pdf.savefig(fig); plt.close(fig)

def texts(tic, f, rows, pred):
    r = dict(rows)
    body = "\n".join(f"- {k}: {val}" for k, val in rows)
    nxt = "; ".join(f"{p['mid_utc']} (+/-{p['err_min']:.0f} min)" for p in pred[:4])
    email = f"""Subject: TIC {tic}: candidate transit signal, P = {f['period']:.5f} d, from an independent TESS search

Hello,

I run an independent search of public TESS light curves. On TIC {tic} I find a periodic transit-like signal that, as of {datetime.date.today()}, I can find no report of on ExoFOP:

{body}

Next predicted transits (UTC): {nxt}.

A complete package is ready: vetting summary, per-transit table, SAP and pixel-level checks, TRICERATOPS inputs and outputs, predicted transits for 12 months, SHA-256 hashes of every input file, and the code at a fixed git commit. I can send it as an attachment or a link.

{AI_NOTE} I'm an independent hobbyist with no institutional affiliation and would welcome corrections.

Thank you for your time,

{AUTHOR['name']}
{AUTHOR['email']}
{AUTHOR['place']}
"""
    rnaas = f"""# A candidate transiting planet signal on TIC {tic} from an independent search of TESS photometry

{AUTHOR['name']}, independent researcher, {AUTHOR['place']} ({AUTHOR['email']})

## Abstract
I report a periodic transit-like signal on TIC {tic} found in public TESS light curves: P = {r['Period']}, depth {r['Depth']}, duration {r['Duration T14']}, implying a radius of {r['Radius (TIC R*)']} if on the target. The signal passes standard photometric and pixel-level vetting; it is a planet candidate, not a validated planet.

## Data and search
SPOC 2-min and TESS-SPOC FFI light curves ({r['Sectors']}) were binned to 10 min, detrended with a 1-day running median, and searched with a GPU box-least-squares search; known objects on the star were masked ({r['Known objects on star']}).

## Vetting
{body}

## Discussion
The signal is not an alias of any catalogued object on the star. Ground-based photometry at the predicted times and high-resolution imaging (where not already public) are needed. Next transits (UTC): {nxt}.

## Figure
Figure 1: phase-folded TESS light curve with box model (transit.png).

## Acknowledgements
This paper includes data collected by the TESS mission, funded by NASA's Science Mission Directorate, obtained from MAST. This research has made use of ExoFOP-TESS and the NASA Exoplanet Archive. {AI_NOTE}

(NOTE, Dec 2026: per ExoFOP's candidate guidelines, RNAAS no longer accepts notes that use open data and standard
open-source tools to present transit candidates, and formal CTOI upload requires a refereed publication. Use this text as
the write-up for a professional collaborator's paper or CTOI submission, not as an RNAAS submission on its own.)
"""
    return email, rnaas

def zenodo_draft(zipf, tic, f):
    tok_file = STATE / "zenodo_token.txt"
    if not tok_file.exists(): return dict(status="no token (state/zenodo_token.txt): skipped")
    tok = tok_file.read_text().strip(); api = "https://zenodo.org/api/deposit/depositions"
    hdr = {"Authorization": f"Bearer {tok}"}
    d = requests.post(api, json={}, headers=hdr, timeout=60).json()
    with open(zipf, "rb") as fh:
        requests.put(f"{d['links']['bucket']}/{zipf.name}", data=fh, headers=hdr, timeout=600).raise_for_status()
    meta = {"metadata": {"title": f"TIC {tic}: candidate transit signal at P = {f['period']:.5f} d (TESS, independent search)",
                         "upload_type": "dataset", "creators": [{"name": "Carter, R", "affiliation": "Independent researcher"}],
                         "description": f"Vetting package for a planet candidate signal on TIC {tic}. Not validated. {AI_NOTE}",
                         "keywords": ["TESS", "exoplanet", "transit", f"TIC {tic}"], "access_right": "open", "license": "cc-by-4.0"}}
    requests.put(f"{api}/{d['id']}", json=meta, headers=hdr, timeout=60).raise_for_status()
    return dict(status="DRAFT (unpublished) - publish it yourself on zenodo.org when ready", id=d["id"], url=d["links"].get("html"))

def build(c, sid, tic, fit, pkg, deep):
    f = json.loads(fit); pkg = pathlib.Path(localize(pkg)); dest = OUTBOX / f"TIC{tic}_s{sid}"
    j, notes, flags, params = exofop(tic)
    prior = prior_reports(j)
    for p in params:
        try: kp = float(p["per"])
        except (TypeError, ValueError): continue
        if alias(f["period"], kp, tol=0.003) is not None:
            prior.append(dict(kind="planet_parameters", who=p.get("puser"), date=p.get("pdate"), what=f"P = {kp}"))
    if prior:
        c.execute("update reviews set status='CHECK_PRIOR' where signal_id=?", (sid,))
        return f"TIC {tic}: prior report on ExoFOP -> CHECK_PRIOR ({prior[0]['who']}, {prior[0]['date']})"
    v = json.load(open(pkg / "verification.json")); deep = json.loads(deep or "{}")
    dest.mkdir(parents=True, exist_ok=True); ev = dest / "evidence"; ev.mkdir(exist_ok=True)
    for p in pkg.iterdir():
        if p.is_file(): shutil.copy2(p, ev / p.name)
    rows = facts(tic, f, v, deep, pkg); pred = predicted(f)
    summary_pdf(dest / "VETTING_SUMMARY.pdf", tic, rows, pred, pkg)
    with open(dest / "predicted_transits.csv", "w") as fh:
        fh.write(",".join(pred[0]) + "\n" + "\n".join(",".join(str(x) for x in r.values()) for r in pred) + "\n")
    from .formats import package_tables
    package_tables(dest, tic, f, pkg / "in_transit_data.csv", pred)
    ctoi = (pkg / "exofop_candidate_fields.csv").read_text().replace("(your ExoFOP tag)", "").replace("(required by ExoFOP: peer-reviewed paper)", "")
    (dest / "exofop_ctoi_fields.csv").write_text(ctoi)
    email, rnaas = texts(tic, f, rows, pred)
    (dest / "RNAAS_DRAFT.md").write_text(rnaas, encoding="utf-8")
    files = sorted(p for p in dest.rglob("*") if p.is_file() and p.suffix != ".zip" and p.name not in ("SHA256SUMS.txt", "manifest.json"))
    (dest / "SHA256SUMS.txt").write_text("".join(f"{sha(p)}  {p.relative_to(dest).as_posix()}\n" for p in files))
    zipf = dest / f"TIC{tic}_candidate_package_{datetime.date.today()}.zip"
    with zipfile.ZipFile(zipf, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files + [dest / "SHA256SUMS.txt"]: z.write(p, p.relative_to(dest))
    try: zen = zenodo_draft(zipf, tic, f)
    except Exception as e: zen = dict(status=f"failed: {repr(e)[:150]}")
    man = dict(tic=tic, signal_id=sid, created=now(), status="AWAITING_APPROVAL", period=f["period"], depth_ppm=f["depth_ppm"],
               rp_re=f["rp_re"], zip=zipf.name, zip_sha256=sha(zipf), zip_mb=round(zipf.stat().st_size / 1e6, 2),
               zenodo=zen, notice_draft=None, exofop_posted=False, emailed=[], next_transits=pred[:4],
               post_checklist=["Upload VETTING_SUMMARY.pdf to the star's ExoFOP page (Files > Other) - needs your ExoFOP account",
                               "Publish the Zenodo draft (permanent DOI + timestamp) - needs your click",
                               "Approve the notice draft created for this package - needs your OK"])
    (dest / "manifest.json").write_text(json.dumps(man, indent=1, default=str))
    c.execute("update reviews set status='OUTBOX' where signal_id=?", (sid,))
    return f"TIC {tic}: packaged -> {dest}"

def index():
    ms = [json.load(open(p)) for p in sorted(OUTBOX.glob("*/manifest.json"))]
    lines = ["# Vic outbox", "", f"Updated {now()} UTC. Nothing here has been sent or published automatically.", "",
             "| TIC | Period (d) | Depth (ppm) | Rp (Re) | Status | Zenodo | notice draft | Next transit (UTC) |", "|---|---|---|---|---|---|---|---|"]
    for m in ms:
        lines.append(f"| {m['tic']} | {m['period']:.5f} | {m['depth_ppm']:.0f} | {m['rp_re']:.2f} | {m['status']} | "
                     f"{m['zenodo'].get('status', '')[:30]} | {m.get('notice_draft') or '-'} | {m['next_transits'][0]['mid_utc'] if m['next_transits'] else '-'} |")
    (OUTBOX / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

def run(only=None):
    OUTBOX.mkdir(exist_ok=True); c = connect()
    rows = c.execute("select signal_id, tic, fit, package, deep from reviews where status='STRONG' and deep is not null").fetchall()
    for sid, tic, fit, pkg, deep in rows:
        if only and tic not in only: continue
        if (OUTBOX / f"TIC{tic}_s{sid}" / "manifest.json").exists(): continue
        try: print(build(c, sid, tic, fit, pkg, deep), flush=True)
        except Exception: print("publish error", tic, traceback.format_exc()[-600:], flush=True)
    index()

if __name__ == "__main__":
    run()
