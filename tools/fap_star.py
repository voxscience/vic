"""Per-star false-alarm probability of a candidate signal against the star's own systematics and noise.

  .venv\\Scripts\\python.exe tools\\fap_star.py TIC PERIOD [N]

Null hypothesis: the signal is produced by this star's noise and instrumental systematics, not by a periodic
transit. Null light curves keep every sector's own noise but destroy cross-sector periodicity:
  - N sector-scrambled copies (independent permutations of sector time slots), and
  - N inverted-and-scrambled copies (dips become brightenings, so even a real transit cannot contribute).
Each null copy is searched with the live pipeline (known objects masked, as in production). The statistic is
the strongest periodic signal's SNR in each copy. FAP = (1 + number of null copies whose maximum SNR >= the
candidate's SNR) / (N_total + 1)  [a conservative permutation p-value].

This complements TRICERATOPS, which tests astrophysical false positives, not instrumental false alarms
(Burke et al. 2019). Output: state/fap/TIC<tic>.json, .ecsv (null maxima) and a Markdown summary."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import ROOT as DATA
import sys, json, pathlib, time, numpy as np
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vic.provenance import Run
from vic.db import connect
from vic.fetch import plan, download_star
from vic.analyze import prepare, analyze
from vic.known import load as load_known
from vic import truth
from vic.config import settings_hash

_W = {}
def _init(state):
    """Worker process: the star's light curves etc. arrive once, not per chunk."""
    _W.update(state)

def _chunk(ks):
    """Null copies for scramble numbers ks: same seeds and code as the serial loop, so the rows are identical (decision 0051)."""
    lcm, row, kn, meta, tic = _W["lcm"], _W["row"], _W["kn"], _W["meta"], _W["tic"]
    out = []
    for k in ks:
        for method in ("scramble", "invert+scramble"):
            base = truth.invert(lcm) if method.startswith("invert") else lcm
            lx = truth.scramble(base, tic, k=k)
            _, sx, _ = analyze(tic, prepare(lx, row), meta, row, kn)
            out.append((k, method, max_snr(sx), int(any(x.get("verdict") == "CANDIDATE" for x in sx))))
    return out

def max_snr(sigs):
    s = [x["snr"] for x in sigs if x.get("kind") == "periodic" and x.get("snr") is not None]
    return max(s) if s else 0.0

def main():
    tic, period = int(sys.argv[1]), float(sys.argv[2])
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    import os
    workers = int(os.environ.get("FAP_WORKERS", "1"))          # decision 0051: >1 splits the nulls over processes, same result
    out = pathlib.Path(os.environ.get("FAP_OUT") or (DATA / "state" / "fap")); out.mkdir(parents=True, exist_ok=True)
    with Run("fap", note=f"TIC {tic} P={period}") as run, ThreadPoolExecutor(12) as pool:
        c = connect()
        r = c.execute("SELECT tic,priority,nsec,tmag,teff,rad,known_toi,ra,dec,sectors FROM targets WHERE tic=?", (tic,)).fetchone()
        row = dict(zip(("tic", "priority", "nsec", "tmag", "teff", "rad", "known_toi", "ra", "dec", "sectors"), r))
        lc = download_star(tic, plan(tic, row["ra"], row["dec"], row["sectors"]), pool)
        kn = load_known().get(tic, [])
        _, sigs, _ = analyze(tic, prepare(lc, row), lc["meta"], row, kn)
        hit = [s for s in sigs if s.get("kind") == "periodic" and s.get("period") and abs(s["period"] / period - 1) < 0.003]
        if not hit:
            raise SystemExit(f"signal at P={period} not found in the real light curve; signals: "
                             + ", ".join(f"{s.get('period')}:{s.get('snr')}" for s in sigs))
        snr0 = float(hit[0]["snr"])
        run.log("real_signal", period=hit[0]["period"], snr=snr0, verdict=hit[0]["verdict"])
        rows = []
        lcm = truth.mask_known_raw(lc, kn)   # known planets removed at their real times before scrambling
        if workers > 1:
            import multiprocessing as mp
            from concurrent.futures import ProcessPoolExecutor
            ks = list(range(1, n + 1)); size = max(1, -(-n // (workers * 4)))
            with ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn"), initializer=_init,
                                     initargs=(dict(lcm=lcm, row=row, kn=kn, meta=lc["meta"], tic=tic),)) as ex:
                for part in ex.map(_chunk, [ks[i:i + size] for i in range(0, n, size)]): rows += part
            exceed = sum(1 for x in rows if x[2] >= snr0)
            print(f"{n}/{n}: null copies {len(rows)}, exceeding SNR {snr0:.2f}: {exceed} ({workers} processes)", flush=True)
            run.log("progress", k=n, exceed=exceed, workers=workers)
        for k in (range(1, n + 1) if workers <= 1 else ()):
            for method in ("scramble", "invert+scramble"):
                base = truth.invert(lcm) if method.startswith("invert") else lcm
                lx = truth.scramble(base, tic, k=k)
                _, sx, _ = analyze(tic, prepare(lx, row), lc["meta"], row, kn)
                m = max_snr(sx)
                rows.append((k, method, m, int(any(x.get("verdict") == "CANDIDATE" for x in sx))))
            if k % 20 == 0:
                exceed = sum(1 for x in rows if x[2] >= snr0)
                print(f"{k}/{n}: null copies {len(rows)}, exceeding SNR {snr0:.2f}: {exceed}", flush=True)
                run.log("progress", k=k, exceed=exceed)
        exceed = sum(1 for x in rows if x[2] >= snr0)
        fap = (1 + exceed) / (len(rows) + 1)
        nulls = np.array([x[2] for x in rows])
        res = dict(tic=tic, period=hit[0]["period"], snr=snr0, n_null=len(rows), n_exceed=exceed, fap=fap,
                   fap_upper_95=(exceed + 3.0) / (len(rows) + 1) if exceed == 0 else None,
                   null_max_snr_quantiles={q: float(np.quantile(nulls, q)) for q in (0.5, 0.9, 0.99, 1.0)},
                   null_candidates=int(sum(x[3] for x in rows)), run_id=run.id, settings_hash=settings_hash(),
                   method="sector-scramble and invert+scramble permutation test; tools/fap_star.py")
        (out / f"TIC{tic}.json").write_text(json.dumps(res, indent=1))
        with open(out / f"TIC{tic}_nulls.ecsv", "w") as fh:
            fh.write("# %ECSV 1.0\n# ---\n# datatype:\n# - {name: k, datatype: int64}\n# - {name: method, datatype: string}\n"
                     "# - {name: max_snr, datatype: float64}\n# - {name: any_candidate, datatype: int64}\n"
                     f"# meta: {{tic: {tic}, period_d: {period}, run_id: {run.id}}}\nk method max_snr any_candidate\n")
            for x in rows: fh.write(f"{x[0]} {x[1]} {x[2]:.4f} {x[3]}\n")
        for f in (out / f"TIC{tic}.json", out / f"TIC{tic}_nulls.ecsv"): run.output(f, "false-alarm test")
        print(json.dumps(res, indent=1))

if __name__ == "__main__":
    main()
