"""Decision 0079 (trust test C1): calibration of the physical transit fit (vic/physfit.py) by simulation. Truths are drawn from
a realistic region of the fit's prior, light curves simulated at TESS 2-minute cadence over one sector with white noise, fitted with
the production settings (exp_min 2, max_steps 40000), and the coverage of the reported intervals is counted: the 68% interval of
rp/rs and the 95% intervals of b and of the density ratio must contain the truth at their nominal rates (Cook, Gelman & Rubin 2006;
Talts et al. 2018 use rank statistics; coverage is the summary-level form). Seeds fixed; one JSON line per simulation.
Usage: c1_sbc.py run <out.jsonl> <shard> <nshards> [n_sims=60] | report <out.jsonl>"""
import sys, os, json, pathlib as _p, numpy as np
sys.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))


def draw(i):
    rng = np.random.default_rng(int(os.environ.get("C1_SEED_BASE", 20270101)) + i)     # 0098: fresh draw = new base
    rp = rng.uniform(0.02, 0.12); b = rng.uniform(0, 0.9); rho = 10 ** rng.uniform(-0.7, 0.7)     # g/cm3 (Sun 1.41)
    P = rng.uniform(2, 10); snr = rng.uniform(15, 60); u1, u2 = 0.36 + rng.normal(0, 0.05), 0.30 + rng.normal(0, 0.05)
    if os.environ.get("C1_PRIOR") == "0110":      # decision 0110: truths drawn from the fit's own priors (Talts et al. 2018)
        from vic.physfit import PRIOR_0110 as Q, _ld
        u1p, u2p = _ld(5700.0)
        rp = rng.uniform(*Q["rp"]); b = rng.uniform(0, 1 + rp); rho = 10 ** rng.uniform(*Q["lrho"])
        while True:                                  # the fit's limb-darkening prior, restricted to physical (q1, q2) in (0, 1)
            u1, u2 = u1p + rng.normal(0, Q["ld_sigma"]), u2p + rng.normal(0, Q["ld_sigma"])
            q1 = (u1 + u2) ** 2; q2 = u1 / (2 * (u1 + u2)) if u1 + u2 != 0 else -1
            if 0 < q1 < 1 and 0 < q2 < 1: break
        lnj_rel = rng.uniform(*Q["lnj_rel"])
        return dict(i=i, rp=rp, b=b, rho=rho, P=P, snr=snr, u1=u1, u2=u2, lnj_rel=lnj_rel, seed=int(rng.integers(1 << 30)))
    return dict(i=i, rp=rp, b=b, rho=rho, P=P, snr=snr, u1=u1, u2=u2, seed=int(rng.integers(1 << 30)))


def run(out, shard, nsh, n=60):
    from vic import physfit
    outp = _p.Path(out); done = {json.loads(l)["i"] for l in open(outp)} if outp.exists() else set()
    for i in range(int(shard), int(n), int(nsh)):
        if i in done or (os.environ.get("C1_ONLY") and str(i) not in os.environ["C1_ONLY"].split(",")): continue
        x = draw(i); rng = np.random.default_rng(x["seed"])
        t = np.arange(1500.0, 1527.0, 2 / 1440); t0 = 1500.0 + rng.uniform(0, x["P"])
        q1 = (x["u1"] + x["u2"]) ** 2; q2 = x["u1"] / (2 * (x["u1"] + x["u2"]))
        mod, a, _ = physfit._model(np.array([t0, 0.0, x["rp"], x["b"], np.log10(x["rho"]), q1, q2, -12.0]), t, x["P"], 2 / 1440)
        dur = x["P"] / np.pi * np.arcsin(min(1.0, np.sqrt(max((1 + x["rp"]) ** 2 - x["b"] ** 2, 1e-9)) / a))
        intr = np.abs((((t - t0) / x["P"] + 0.5) % 1 - 0.5) * x["P"]) < dur / 2
        noise = x["rp"] ** 2 * np.sqrt(max(intr.sum(), 1)) / x["snr"]
        if "lnj_rel" in x: noise = noise / np.sqrt(1 + np.exp(2 * x["lnj_rel"]))   # 0110: white sigma + jitter keep the drawn SNR
        r = mod + noise * np.sqrt(1 + np.exp(2 * x.get("lnj_rel", -np.inf))) * rng.standard_normal(len(t))
        rec = dict(x, a_rs=float(a), dur_h=float(dur * 24), noise=float(noise))
        try:
            o = physfit.fit(t, r, np.full(len(t), noise), x["P"], t0, dur, x["rp"] ** 2, teff=5700, rho_cat=x["rho"], exp_min=2.0, seed=1, conv=os.environ.get("C1_CONV"), prior=os.environ.get("C1_PRIOR"))
            rec.update(rp_rs=o.get("rp_rs"), b_95=o.get("b_95"), rho_ratio_95=o.get("rho_ratio_95"), rho_ratio=o.get("rho_ratio"),
                       converged=o.get("converged"), autocorr_steps=o.get("autocorr_steps"), rhat_max=o.get("rhat_max"), ess_min=o.get("ess_min"), error=o.get("error"),
                       ess_bulk=o.get("ess_bulk"), ess_tail=o.get("ess_tail"), n_distinct_starts=o.get("n_distinct_starts"), convergence_rule=o.get("convergence_rule"), sampler=o.get("sampler"))
        except Exception as e: rec["error"] = repr(e)[:200]
        with open(outp, "a") as f: f.write(json.dumps(rec, default=float) + "\n")


def report(out):
    from scipy.stats import binom
    R = [json.loads(l) for l in open(out)]; ok = [r for r in R if not r.get("error") and r.get("rp_rs")]
    n = len(ok); print(f"simulations {len(R)}; fitted {n}; converged {sum(bool(r['converged']) for r in ok)}")
    tests = [("rp/rs 68%", lambda r: r["rp_rs"][1] <= r["rp"] <= r["rp_rs"][2], 0.68),
             ("b 95%", lambda r: r["b_95"][0] <= r["b"] <= r["b_95"][1], 0.95),
             ("density ratio 95%", lambda r: r["rho_ratio_95"][0] <= 1.0 <= r["rho_ratio_95"][1], 0.95)]
    for name, f, p in tests:
        k = sum(bool(f(r)) for r in ok); lo = binom.ppf(0.005, n, p); hi = binom.ppf(0.995, n, p)
        print(f"{name}: {k}/{n} = {100 * k / max(n, 1):.0f}% (nominal {100 * p:.0f}%; 99% acceptance {lo:.0f}-{hi:.0f}) -> {'PASS' if lo <= k <= hi else 'FAIL'}")


if __name__ == "__main__":
    {"run": lambda: run(*sys.argv[2:6]), "report": lambda: report(sys.argv[2])}[sys.argv[1]]()
