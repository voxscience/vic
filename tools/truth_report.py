"""Truth-meter report: measured completeness and false-alarm rate (council improvements 1-2).

Writes docs/truth/latest.md, state/truth/completeness.ecsv, state/truth/falsealarms.ecsv and a PNG map of
recovery by planet radius and period. Uses only hunt runs (dev runs and gate runs excluded)."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import ROOT as DATA
import sys, json, pathlib, sqlite3, time, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = DATA / "state" / "truth"; DOC = OUT   # regenerated daily, so kept outside git; copied into releases

def ecsv(path, cols, rows, meta):
    with open(path, "w") as fh:
        fh.write("# %ECSV 1.0\n# ---\n# datatype:\n")
        for name, dt, unit in cols:
            fh.write(f"# - {{name: {name}, datatype: {dt}" + (f", unit: {unit}" if unit else "") + "}\n")
        fh.write(f"# meta: {json.dumps(meta)}\n" + " ".join(c[0] for c in cols) + "\n")
        for r in rows: fh.write(" ".join(str(x) for x in r) + "\n")

def wilson(k, n, z=1.0):
    if n == 0: return (np.nan, np.nan, np.nan)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; w = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - w, c + w

def main():
    OUT.mkdir(parents=True, exist_ok=True); DOC.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DATA / "state" / "vic.db", timeout=60)
    hunt = "run_id IN (SELECT run_id FROM runs WHERE kind='hunt' AND dev=0)"
    inj = np.array(c.execute(f"SELECT rp_re, period, coalesce(recovered,0), coalesce(rec_verdict='CANDIDATE',0), n_in_data FROM injections WHERE {hunt}").fetchall(), dtype=float)
    fa = c.execute(f"SELECT method, COUNT(DISTINCT tic) FROM truth_stars WHERE method IN ('invert','scramble') AND {hunt} GROUP BY method").fetchall()
    fc = c.execute(f"SELECT method, verdict, COUNT(*) FROM falsealarms WHERE {hunt} GROUP BY method, verdict").fetchall()
    utc = time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())
    lines = [f"# Truth meter report, {utc}", ""]
    if len(inj) == 0:
        lines += ["No injections from production hunt runs yet."]
    else:
        rb = [0.7, 1.0, 1.5, 2.0, 3.0, 4.0]; pb = [1, 3, 10, 30, 100]
        rows = []
        for i in range(len(rb) - 1):
            for j in range(len(pb) - 1):
                m = (inj[:, 0] >= rb[i]) & (inj[:, 0] < rb[i + 1]) & (inj[:, 1] >= pb[j]) & (inj[:, 1] < pb[j + 1])
                n, k = int(m.sum()), int(inj[m, 3].sum())
                p, lo, hi = wilson(k, n)
                rows.append((rb[i], rb[i + 1], pb[j], pb[j + 1], n, k, round(p, 3) if n else "nan", round(lo, 3) if n else "nan", round(hi, 3) if n else "nan"))
        ecsv(OUT / "completeness.ecsv", [("rp_min", "float64", "earthRad"), ("rp_max", "float64", "earthRad"), ("p_min", "float64", "d"),
             ("p_max", "float64", "d"), ("n_injected", "int64", None), ("n_candidate", "int64", None), ("fraction", "float64", None),
             ("lo_1sigma", "float64", None), ("hi_1sigma", "float64", None)], rows, dict(generated=utc, verdict="CANDIDATE"))
        grid = np.array([[r[6] if r[6] != "nan" else np.nan for r in rows[i * 4:(i + 1) * 4]] for i in range(5)], float)
        fig, ax = plt.subplots(figsize=(6, 4))
        im = ax.imshow(grid, origin="lower", vmin=0, vmax=1, cmap="viridis", aspect="auto")
        ax.set_xticks(range(4), [f"{pb[j]}-{pb[j+1]}" for j in range(4)]); ax.set_yticks(range(5), [f"{rb[i]}-{rb[i+1]}" for i in range(5)])
        ax.set_xlabel("Injected period (days)"); ax.set_ylabel("Injected radius (Earth radii)")
        for i in range(5):
            for j in range(4):
                r = rows[i * 4 + j]
                ax.text(j, i, f"{r[5]}/{r[4]}", ha="center", va="center", color="w", fontsize=8)
        fig.colorbar(im, label="Fraction recovered as CANDIDATE"); ax.set_title("Vic measured completeness")
        fig.tight_layout(); fig.savefig(DOC / "completeness.png", dpi=110); plt.close(fig)
        lines += [f"Injected planets: {len(inj)}; recovered with any verdict: {int(inj[:, 2].sum())}; as CANDIDATE: {int(inj[:, 3].sum())}.", "",
                  "![completeness](completeness.png)", ""]
    nstars = dict(fa); counts = {}
    for m, v, k in fc: counts.setdefault(m, {})[v] = k
    lines += ["| Null copies | Stars searched | False CANDIDATEs | Rate per 1,000 stars |", "| --- | --- | --- | --- |"]
    for m in ("invert", "scramble"):
        n = nstars.get(m, 0); k = counts.get(m, {}).get("CANDIDATE", 0)
        lines.append(f"| {m} | {n} | {k} | {1000 * k / n:.1f} |" if n else f"| {m} | 0 | 0 | n/a |")
    (DOC / "latest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))

if __name__ == "__main__":
    main()
