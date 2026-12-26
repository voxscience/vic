"""Everything already known to transit: TESS TOIs, community TOIs (CTOIs) and NASA Exoplanet
Archive confirmed planets. Used to mask known transits and to label re-detections KNOWN."""
import io, requests, numpy as np, pandas as pd
from .config import STATE

UA = {"User-Agent": "vic-pipeline/1.0 (+https://github.com/voxscience/vic)"}

def _csv(url):
    r = requests.get(url, timeout=300, headers=UA); r.raise_for_status()
    return pd.read_csv(io.StringIO(r.text), low_memory=False)

def build():
    rows = []
    toi = _csv("https://exofop.ipac.caltech.edu/tess/download_toi.php?sort=toi&output=csv")
    toi[["TIC ID", "TOI", "TFOPWG Disposition", "TESS Disposition", "Period (days)", "Epoch (BJD)", "Duration (hours)",
         "Depth (ppm)"]].to_csv(STATE / "toi.csv", index=False)
    for r in toi.itertuples(index=False):
        rows.append((int(r[0]), f"TOI-{r[1]}", r[toi.columns.get_loc("Period (days)")],
                     r[toi.columns.get_loc("Epoch (BJD)")], r[toi.columns.get_loc("Duration (hours)")],
                     "EB" if str(r[toi.columns.get_loc("TESS Disposition")]) == "EB" else str(r[toi.columns.get_loc("TFOPWG Disposition")])))
    ct = _csv("https://exofop.ipac.caltech.edu/tess/download_ctoi.php?sort=ctoi&output=csv")
    for r in ct.itertuples(index=False):
        rows.append((int(r[0]), f"CTOI-{r[1]}", r[ct.columns.get_loc("Period (days)")],
                     r[ct.columns.get_loc("Transit Epoch (BJD)")], r[ct.columns.get_loc("Duration (hrs)")],
                     str(r[ct.columns.get_loc("TFOPWG Disposition")])))
    pl = _csv("https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+tic_id,pl_name,pl_orbper,pl_tranmid,pl_trandur"
              "+from+pscomppars+where+tic_id+is+not+null&format=csv")
    for r in pl.itertuples(index=False):
        try:
            rows.append((int(str(r.tic_id).replace("TIC", "").strip()), str(r.pl_name), r.pl_orbper, r.pl_tranmid,
                         r.pl_trandur, "CONFIRMED"))
        except ValueError:
            pass
    try:  # TESS eclipsing-binary catalogue (Prsa et al. 2022), hosted at MAST
        eb = _csv("https://archive.stsci.edu/hlsps/tess-ebs/hlsp_tess-ebs_tess_lcf-ffi_s0001-s0026_tess_v1.0_cat.csv")
        for r in eb.itertuples(index=False):
            P = r.period
            dur = r.prim_width_pf * P * 24 if pd.notna(r.prim_width_pf) and pd.notna(P) else 3.0
            rows.append((int(r.tess_id), f"TESS-EB {r.tess_id}", P, r.bjd0 + 2457000 if pd.notna(r.bjd0) else None, dur, "EB"))
    except Exception as e:
        print("EB catalogue unavailable:", e, flush=True)
    df = pd.DataFrame(rows, columns=["tic", "label", "period", "epoch", "dur_h", "disp"])
    df.to_csv(STATE / "known.csv", index=False)
    print("known objects:", len(df), "on", df.tic.nunique(), "stars", flush=True)
    return df

def load():
    p = STATE / "known.csv"
    if not p.exists():
        build()
    df = pd.read_csv(p)
    out = {}
    for r in df.itertuples(index=False):
        label = r.label + (f" [{r.disp}: known false positive]" if str(r.disp) in ("FP", "FA", "EB") else "")
        out.setdefault(int(r.tic), []).append(dict(toi=label, period=r.period, epoch=r.epoch, dur_h=r.dur_h))
    return out

if __name__ == "__main__":
    build()

def alias(P, kp, tol=0.003, nmax=12):
    """Return the multiple n if P is n*kp or kp/n (n<=nmax) within tolerance, else None."""
    try:
        P, kp = float(P), float(kp)
    except (TypeError, ValueError):
        return None
    if not (np.isfinite(P) and np.isfinite(kp)) or P <= 0 or kp <= 0:
        return None
    for ratio, lab in ((P / kp, "x"), (kp / P, "1/")):
        n = round(ratio)
        if 1 <= n <= nmax and abs(ratio / n - 1) < tol:
            return "" if n == 1 else f"{lab}{n}"
    return None
