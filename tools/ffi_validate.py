"""Validation of the full-frame difference images (decision 0016).

  python tools/ffi_validate.py fetch [n]   pixels of n reviewed stars and n TFOP false positives -> state/ffi_val/*.npz (resumes)
  python tools/ffi_validate.py             measure and judge the stored images, write docs/ops/ffi_validation.md

 real    the signal itself, from full-frame cutouts (ffi) and from the 2-minute target pixel files (tpf): same verdict?
 inject  three box transits per star, with the signal's own depth and length, added to the pixels at the target's position at
         epochs without the real signal: must come back ON_TARGET.
 fp      TOIs retired as FP whose public TFOP comment says the dimming comes from a neighbour: should come back OFF_TARGET
         when the neighbour is further than the 15" limit.
The quality limit is chosen on the stars with an even TIC id; the report quotes the odd ones. Read-only on the database."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import json, sqlite3, sys, traceback, numpy as np
from concurrent.futures import ProcessPoolExecutor, as_completed
from vic.config import STATE, DB
OUT = STATE / "ffi_val"; DOC = _p.Path(__file__).resolve().parents[1] / "docs" / "ops" / "ffi_validation.md"; SHIFT = (0.21, 0.37, 0.63)

def tasks(n):
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); L = []; pick = lambda A, k: [A[i] for i in np.unique(np.linspace(0, len(A) - 1, min(k, len(A))).astype(int))] if A else []
    for sid, tic, dp, ra, dec, tm, P, t0, d, depth, snr, two, st in c.execute(
            "SELECT r.signal_id, r.tic, r.deep, t.ra, t.dec, t.tmag, s.period, s.t0, s.dur_h, s.depth_ppm, s.snr, t.sectors, r.status FROM reviews r JOIN signals s ON s.id=r.signal_id "
            "JOIN targets t ON t.tic=r.tic WHERE r.deep IS NOT NULL ORDER BY (r.status IN ('OUTBOX','STRONG')) DESC, r.tic"):
        j = json.loads(dp)
        L.append(dict(id=f"s{sid}", set="real", tic=tic, ra=ra, dec=dec, P=P, t0=t0 - 2457000, T14=d / 24, tmag=tm, depth=depth / 1e6, snr=snr, two=two, status=st, v2_offset=j.get("diff_offset"), v2_sigma=j.get("diff_sigma")))
    top = [x for x in L if x["status"] in ("OUTBOX", "STRONG")]; L = top + pick([x for x in L if x["status"] not in ("OUTBOX", "STRONG")], max(n - len(top), 0))
    from vic.known import _csv
    from astropy.coordinates import SkyCoord
    toi = _csv("https://exofop.ipac.caltech.edu/tess/download_toi.php?sort=toi&output=csv"); cm = toi["Comments"].fillna("").str
    w = toi[(toi["TFOPWG Disposition"] == "FP") & cm.contains(r"\bNEB\b|nearby EB|NPC|off.?target|event on (?:a )?neighbo|centroid offset", case=False)
            & ~cm.contains(r"possibl|potential|likely|rule[sd]? out|no NEB|cleared|need SG1", case=False) & (toi["Period (days)"] > 0.3) & (toi["Duration (hours)"] > 0) & (toi["Period (days)"] < 25)]
    for r in pick(w.sort_values("TIC ID").to_dict("records"), n):
        p = SkyCoord(str(r["RA"]), str(r["Dec"]), unit=("hourangle", "deg"))
        L.append(dict(set="fp", id=f"TOI{r['TOI']}", tic=int(r["TIC ID"]), ra=float(p.ra.deg), dec=float(p.dec.deg), P=r["Period (days)"], t0=r["Epoch (BJD)"] - 2457000,
                      T14=r["Duration (hours)"] / 24, tmag=r["TESS Mag"], depth=r["Depth (ppm)"] / 1e6, comment=str(r["Comments"])[:160]))
    return L

def fetch_one(x):
    """All images of one star: arrays named kind|sector|dif, err, oot, meta."""
    from vic import ffi_diff as F, fetch
    try:
        real = [(x["P"], x["t0"], x["T14"])]; A = {}; n = 0
        for s in sorted(F.visible_sectors(x["tic"], x["ra"], x["dec"]), reverse=True)[:15]:
            if n >= F.MAX_SECTORS: break
            c = F.cutout(x["ra"], x["dec"], s)
            if c is None: continue
            jobs = [("ffi", c, x["t0"], ())]
            if x["set"] == "real":
                prf = F.Prf(s, c["cam"], c["ccd"], c["col"], c["row"])
                jobs += [(f"inj{k}", F.add_transit(c, prf, x["P"], x["t0"] + f * x["P"], x["T14"], x["depth"], x["tmag"]), x["t0"] + f * x["P"], real) for k, f in enumerate(SHIFT)]
            for kind, cc, t0, oth in jobs:
                im = {}; r = F.sector_row(s, cc, x["P"], t0, x["T14"], oth, im)
                if r: A.update({f"{kind}|{s}|{k}": v.astype(np.float32) if v.ndim == 2 else v for k, v in im[s].items()}); n += kind == "ffi"
        if x["set"] == "real":
            K = {int(k): v for k, v in json.loads((STATE / "sectors.json").read_text()).items()}; m = 0
            for s in sorted((int(v) for v in x["two"].split(",") if v and int(v) in K), reverse=True):
                if m >= F.MAX_SECTORS: break
                c = F.tpf(f"mast:TESS/product/tess{K[s]['ts']}-s{s:04d}-{x['tic']:016d}-{K[s]['scid']}-s_tp.fits"); im = {}
                if c and F.sector_row(s, c, x["P"], x["t0"], x["T14"], (), im): A.update({f"tpf|{s}|{k}": v.astype(np.float32) if v.ndim == 2 else v for k, v in im[s].items()}); m += 1
        np.savez_compressed(OUT / f"{x['set']}-{x['id']}.npz", info=json.dumps(x), **A); return x["id"], len(A) // 4, ""
    except Exception: return x["id"], -1, traceback.format_exc()[-250:]

def measure_file(p):
    from vic import ffi_diff as F
    z = np.load(p); x = json.loads(str(z["info"])); rows = {}
    for k in z.files:
        if not k.endswith("|meta"): continue
        kind, s, _ = k.split("|"); X, Y, cam, ccd, col, row, n, nb = z[k]; im = {a: z[f"{kind}|{s}|{a}"].astype(float) for a in ("dif", "err", "oot")}
        rows.setdefault(kind, []).append(dict(sector=int(s), **F.measure(X, Y, dict(im, n=int(n), n_bad=int(nb)), F.Prf(int(s), int(cam), int(ccd), col, row), F.expected_flux(x["depth"], x["tmag"]) if x["depth"] > 0 else None)))
    return dict(x, rows=rows)

def judge(R, q, snr):
    from vic import ffi_diff as F
    def v(rows): r = F.verdict(rows, q, snr); return r["verdict"], r["best"] if r["verdict"] in ("ON_TARGET", "OFF_TARGET") else None
    return [(x, {k: v(x["rows"].get(k)) for k in (("ffi", "tpf", "inj0", "inj1", "inj2") if x["set"] == "real" else ("ffi",))}) for x in R]

def counts(J):
    c = {}; add = lambda k, v: c.setdefault(k, {}).__setitem__(v, c.setdefault(k, {}).get(v, 0) + 1)
    for x, v in J:
        if x["set"] == "fp": add("fp", v["ffi"][0]); continue
        for k in ("inj0", "inj1", "inj2"): add("inject", v[k][0])
        add("pair", f"{v['ffi'][0]}/{v['tpf'][0]}")
    return c

def main():
    from vic import ffi_diff as F
    with ProcessPoolExecutor(6) as ex: R = list(ex.map(measure_file, sorted(OUT.glob("*.npz"))))
    (STATE / "ffi_val.json").write_text(json.dumps(R, default=float)); tr, te = [x for x in R if x["tic"] % 2 == 0], [x for x in R if x["tic"] % 2]; best = None
    for q in (0.3, 0.5, 0.6, 0.7):
        for s in (0, 3, 5):
            c = counts(judge(tr, q, s)); i = c.get("inject", {}); on, off = i.get("ON_TARGET", 0), i.get("OFF_TARGET", 0); share = on / max(on + off, 1)
            print(q, s, "inject on/off", on, off, "fp", c.get("fp"), "pairs", c.get("pair"))
            key = (share >= 0.97, on if share >= 0.97 else share)         # at most 3% of real on-target signals lost, then the most decisions
            if best is None or key > best[0]: best = (key, q, s)
    _, q, s = best; J = judge(te, q, s); c = counts(J); ALL = judge(R, q, s); i, p, f = c.get("inject", {}), c.get("pair", {}), c.get("fp", {})
    both = {k: v for k, v in p.items() if set(k.split("/")) <= {"ON_TARGET", "OFF_TARGET"}}; same = sum(v for k, v in both.items() if len(set(k.split("/"))) == 1)
    pc = lambda a, b: f"{a} of {b}" + (f" ({a / b:.0%})" if b else "")
    md = ["# Full-frame difference images: validation", "", f"tools/ffi_validate.py on {sum(x['set'] == 'real' for x in R)} reviewed stars and {sum(x['set'] == 'fp' for x in R)} TFOP false positives. "
          f"Limits chosen on the stars with even TIC ids: quality at least {q}, fitted flux at least {s} sigma. The table is for the odd ones.", "",
          "| test | usable | correct among usable | inconclusive or no data |", "|---|---|---|---|",
          f"| transits injected at the target come back on target | {i.get('ON_TARGET', 0) + i.get('OFF_TARGET', 0)} | {pc(i.get('ON_TARGET', 0), i.get('ON_TARGET', 0) + i.get('OFF_TARGET', 0))} | {i.get('INCONCLUSIVE', 0) + i.get('NO_DATA', 0)} |",
          f"| full-frame and target-pixel verdicts agree | {sum(both.values())} | {pc(same, sum(both.values()))} | {sum(p.values()) - sum(both.values())} |",
          f"| TFOP false positives on a neighbour are off target | {f.get('ON_TARGET', 0) + f.get('OFF_TARGET', 0)} | {pc(f.get('OFF_TARGET', 0), f.get('ON_TARGET', 0) + f.get('OFF_TARGET', 0))} | {f.get('INCONCLUSIVE', 0) + f.get('NO_DATA', 0)} |",
          "", "A neighbour closer than 15\" to the target cannot be told apart by this rule, so some TFOP false positives must pass.", "", "## Current leads that are off target", "",
          "Signals in the outbox or marked STRONG, and every other reviewed signal of the sample, whose full-frame image is off target.", "", "| TIC | status | offset \" (full frame) | quality | flux sigma | target pixels | v2 offset \" (sigma) |", "|---|---|---|---|---|---|---|"]
    for x, v in sorted((a for a in ALL if a[0]["set"] == "real" and a[1]["ffi"][0] == "OFF_TARGET"), key=lambda a: (a[0]["status"], a[0]["tic"])):
        b, t = v["ffi"][1], v["tpf"]; md.append(f"| {x['tic']} | {x['status']} | {b['offset_arcsec']:.0f} | {b['quality']:.2f} | {b['fit_snr']:.0f} | {t[0]}{f' {t[1]["offset_arcsec"]:.0f}' if t[1] else ''} | {x['v2_offset']} ({x['v2_sigma']}) |")
    fs = [(x, F.far_source(x["rows"].get("ffi", [])), any(F.far_source(x["rows"].get(k, [])) for k in ("inj0", "inj1", "inj2"))) for x in R if x["set"] == "real"]
    md += ["", "## A source outside the fit window that dims with the signal in two or more sectors", "", "A warning only. " + f"It appears for {sum(a for _, a, _ in fs)} of {len(fs)} signals at the real epochs, and for {sum(b for _, _, b in fs)} stars at the shifted epochs of the injections, where it can only be chance.", "",
           *[f"- TIC {x['tic']} ({x['status']})" + (": also at shifted epochs" if b else "") for x, a, b in fs if a]]
    DOC.parent.mkdir(parents=True, exist_ok=True); DOC.write_text("\n".join(md) + "\n"); print("\n".join(md))

if __name__ == "__main__":
    if sys.argv[1:2] == ["fetch"]:
        OUT.mkdir(exist_ok=True); T = [x for x in tasks(int(sys.argv[2]) if len(sys.argv) > 2 else 90) if not (OUT / f"{x['set']}-{x['id']}.npz").exists()]; print(len(T), "to do", flush=True)
        with ProcessPoolExecutor(6) as ex:
            for k in as_completed([ex.submit(fetch_one, x) for x in T]): print(*k.result(), flush=True)
        print("fetch finished", flush=True)
    else: main()
