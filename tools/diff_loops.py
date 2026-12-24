"""Decision 0083 applied to trust test C2: difference-image rule loops by arithmetic on stored per-sector measurements
(tools/diffimg_bench.py planets/NEBs, tools/neb_inject.py sky-fixed injections). verdict() is verify.diff_verdict_v3 with its
constants as parameters. Selection (fixed before results): maximise caught simulated NEBs at >= 1 px plus real TFOP NEBs, subject
to the one-sided 95% upper bound on CP/KP called off target <= LIMIT (0077 pass mark 5%; the 2% A4 figure also reported); 5-fold
CV by TIC; pooled held-out estimate.
  python tools/diff_loops.py OUT_DIR PLANETS_NEB.jsonl[,..] INJECT.jsonl[,..] [LIMIT]"""
import sys, json, itertools, hashlib, pathlib as _p
import numpy as np
from scipy.stats import beta

TMAG_SAT = 7.5


def cp_upper(k, n): return 1.0 if n == 0 or k >= n else float(beta.ppf(0.95, k + 1, n - k))


def verdict(di, tmag, gate=7.0, sector_min=3.0, floor=2.5, s_big=3.0, o_big=10.5, s_alt=4.0, o_alt=5.3, coh_min=0.5, both=True):
    if tmag is not None and np.isfinite(tmag) and tmag < TMAG_SAT: return "inconclusive"
    g = [x for x in di if (x.get("snr_src") or 0) >= sector_min and np.isfinite(x.get("dx_src", np.nan))]
    tot = float(np.sqrt(sum(x["snr_src"] ** 2 for x in g)))
    if tot < gate: return "inconclusive"
    w = np.array([x["snr_src"] ** 2 for x in g]); sky = all(x.get("cd") for x in g); big = {}
    for ref in ("wcs", "oot"):
        dx, dy = [], []
        for x in g:
            a = x["dx_src"] - (x.get("dx_oot", 0) if ref == "oot" else 0); b = x["dy_src"] - (x.get("dy_oot", 0) if ref == "oot" else 0)
            if sky: a, b = (np.asarray(x["cd"], float) / 21.0) @ np.array([a, b])
            dx.append(a); dy.append(b)
        dx, dy = np.array(dx), np.array(dy); mx, my = np.average(dx, weights=w), np.average(dy, weights=w); e = 1 / np.sqrt(w.sum())
        if len(g) >= 3: e = max(e, float(np.hypot(np.std(dx, ddof=1), np.std(dy, ddof=1)) / np.sqrt(2 * len(g))))
        off = float(np.hypot(mx, my) * 21); sig = off / float(np.hypot(e * 21, floor))
        ang = np.arctan2(dy, dx); coh = float(np.hypot(np.cos(ang).mean(), np.sin(ang).mean())) if len(g) > 1 else 1.0
        big[ref] = ((sig > s_big and off >= o_big) or (sig > s_alt and off >= o_alt)) and coh >= coh_min
    return "off_target" if (big["wcs"] and big["oot"] if both else big["wcs"]) else "on_target"


def grid():
    for gate, floor, (s_big, o_big), coh, both in itertools.product((5.0, 7.0, 10.0), (1.5, 2.5, 4.0),
                                                                   ((3.0, 10.5), (3.0, 7.0), (4.0, 10.5), (3.0, 15.0), (5.0, 10.5)),
                                                                   (0.3, 0.5, 0.7), (True, False)):
        yield dict(gate=gate, floor=floor, s_big=s_big, o_big=o_big, s_alt=s_big + 1, o_alt=o_big / 2, coh_min=coh, both=both)


def fold(tic): return int(hashlib.sha256(f"fold:{tic}".encode()).hexdigest(), 16) % 5


def load(spec): return [json.loads(l) for f in spec.split(",") for l in open(f) if "error" not in l]


def main():
    out = _p.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    D = [r for r in load(sys.argv[2]) if r.get("sectors")]; I = [r for r in load(sys.argv[3]) if r.get("sectors")]
    import os
    if os.environ.get("POP"):      # decision 0083: the sealed holdout part of the population is never used here
        hold = {x["tic"] for x in json.load(open(os.environ["POP"]))["sample"] if x["part"] == "holdout"}
        D = [r for r in D if r["tic"] not in hold]; I = [r for r in I if r["tic"] not in hold]
    LIM = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
    G = list(grid()); log = open(out / "loops.jsonl", "w"); n = 0
    # verdicts once per object and variant (arithmetic), then folds
    tm = lambda r: r.get("tmag")
    V = [[verdict(r["sectors"], tm(r), **p) for p in G] for r in D]; VI = [[verdict(r["sectors"], tm(r), **p) for p in G] for r in I]
    held = []
    for k in range(5):
        best = None
        for j, p in enumerate(G):
            pl = [V[i][j] for i, r in enumerate(D) if r["label"] == "planet" and fold(r["tic"]) != k]
            nb = [V[i][j] for i, r in enumerate(D) if r["label"] == "neb" and fold(r["tic"]) != k]
            ij = [VI[i][j] for i, r in enumerate(I) if r["sep_px"] >= 1 and fold(r["tic"]) != k]
            kp = pl.count("off_target"); score = nb.count("off_target") + ij.count("off_target"); ok = cp_upper(kp, len(pl)) <= LIM
            log.write(json.dumps(dict(loop=n, fold=k, params=p, train_planets_off=[kp, len(pl)], train_caught=score, admissible=ok)) + "\n"); n += 1
            if ok and (best is None or score > best[1]): best = (j, score)
        if best:
            j = best[0]
            pl = [V[i][j] for i, r in enumerate(D) if r["label"] == "planet" and fold(r["tic"]) == k]
            nb = [V[i][j] for i, r in enumerate(D) if r["label"] == "neb" and fold(r["tic"]) == k]
            ij = [VI[i][j] for i, r in enumerate(I) if r["sep_px"] >= 1 and fold(r["tic"]) == k]
            held.append(dict(fold=k, params=G[j], planets_off=[pl.count("off_target"), len(pl)], neb_off=[nb.count("off_target"), len(nb)],
                             inject_off=[ij.count("off_target"), len(ij)]))
    j0 = next(j for j, p in enumerate(G) if p == dict(gate=7.0, floor=2.5, s_big=3.0, o_big=10.5, s_alt=4.0, o_alt=5.25, coh_min=0.5, both=True))
    cur = lambda j: dict(planets_off=[sum(V[i][j] == "off_target" for i, r in enumerate(D) if r["label"] == "planet"), sum(r["label"] == "planet" for r in D)],
                         neb_off=[sum(V[i][j] == "off_target" for i, r in enumerate(D) if r["label"] == "neb"), sum(r["label"] == "neb" for r in D)],
                         inject_ge1px=[sum(VI[i][j] == "off_target" for i, r in enumerate(I) if r["sep_px"] >= 1), sum(r["sep_px"] >= 1 for r in I)])
    S = dict(loops=n, variants=len(G), limit=LIM, heldout=held,
             cv=dict(planets_off=[sum(h["planets_off"][0] for h in held), sum(h["planets_off"][1] for h in held)],
                     neb_off=[sum(h["neb_off"][0] for h in held), sum(h["neb_off"][1] for h in held)],
                     inject_off=[sum(h["inject_off"][0] for h in held), sum(h["inject_off"][1] for h in held)]),
             current_v3=cur(j0))
    (out / "summary.json").write_text(json.dumps(S, indent=1, default=str)); print(json.dumps({k: v for k, v in S.items() if k != "heldout"}, indent=1, default=str))
    for h in held: print(h)


if __name__ == "__main__":
    main()
