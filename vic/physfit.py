"""Trust test C1 (decision 0060): physical transit fit. Limb-darkened Mandel & Agol model (batman, Kreidberg 2015), sampled
with emcee (Foreman-Mackey et al. 2013). Circular orbit. Free: t0, P, Rp/R*, b, stellar density (log10, g/cm3), quadratic limb
darkening in Kipping's (2013) q1, q2 with Gaussian priors on u1, u2 from the Claret-style table already used for injections
(truth.py, sigma 0.1), and a white-noise jitter. 10-minute integration modelled (supersampling 7).
Outputs posterior medians and 68% intervals for Rp/R*, b, the transit-implied stellar density and T14; the grazing test
(probability that b + Rp/R* > 1, Seager & Mallen-Ornelas 2003); and the density ratio to the catalogue value with its spread.
Only points within 3 transit durations of a transit are used."""
import numpy as np

G_CGS = 6.674e-8


# Decision 0110: priors of the fit = the distribution the C1 simulations draw their truths from (Talts et al. 2018).
# Rp/R* 0.01-0.3 (deeper dips are binaries for this pipeline's purpose); b U(0, 1 + Rp/R*); log10 rho* U(-2, 2) g/cm3
# (0.01: evolved subgiants; 100: late M dwarfs, TRAPPIST-1 ~ 53 rho_sun = 75 g/cm3); jitter ln(j/sigma) U(-5, 0); limb darkening
# Gaussian(table value, 0.1) in u1, u2 as before.
PRIOR_0110 = dict(rp=(0.01, 0.3), lrho=(-2.0, 2.0), lnj_rel=(-5.0, 0.0), ld_sigma=0.1)

def _a_rs(rho_cgs, P_d):
    return (G_CGS * rho_cgs * (P_d * 86400.0) ** 2 / (3 * np.pi)) ** (1 / 3)


def _ld(teff):
    from .truth import _TEFF, _U1, _U2
    tc = float(np.clip(teff or 5700.0, 3000, 7000))
    return float(np.interp(tc, _TEFF, _U1)), float(np.interp(tc, _TEFF, _U2))


def _model(params, t, P, exp_d):
    import batman
    t0, dP, rp, b, lrho, q1, q2, _ = params
    Pp = P + dP; a = _a_rs(10 ** lrho, Pp)
    inc = np.degrees(np.arccos(np.clip(b / a, 0, 1)))
    u1, u2 = 2 * np.sqrt(q1) * q2, np.sqrt(q1) * (1 - 2 * q2)
    p = batman.TransitParams(); p.t0, p.per, p.rp, p.a, p.inc, p.ecc, p.w, p.u, p.limb_dark = t0, Pp, rp, a, inc, 0.0, 90.0, [u1, u2], "quadratic"
    m = batman.TransitModel(p, t, supersample_factor=7, exp_time=exp_d)
    return m.light_curve(p) - 1.0, a, inc


def _split_rhat_ess(chain, tau):
    """Split-Rhat (Gelman et al. 2013; walkers as chains, each split in half) maximised over parameters, and the bulk effective
    sample size n_walkers * n_steps / tau minimised over parameters. chain: (steps, walkers, params) after burn-in."""
    n = chain.shape[0] // 2
    if n < 10: return float("inf"), 0.0
    halves = np.concatenate([chain[:n], chain[n:2 * n]], axis=1)          # (n, 2*walkers, params)
    W = halves.var(axis=0, ddof=1).mean(axis=0); B = n * halves.mean(axis=0).var(axis=0, ddof=1)
    rhat = np.sqrt(((n - 1) / n * W + B / n) / W)
    ess = chain.shape[0] * chain.shape[1] / np.asarray(tau)
    return float(np.nanmax(rhat)), float(np.nanmin(ess))

V3_K, V3_PARAMS, V4_MAX_STEPS = 4, (0, 1, 2, 3, 4), 100000       # ensembles; diagnosed parameters: t0, dP, Rp/R*, b, log10 rho (the reported quantities)


def _v3_draws(sampler, tau):
    """One ensemble as one chain for R-hat: discard 2 tau, thin by tau (walkers of one ensemble are not independent; emcee docs
    'Autocorrelation analysis'), flatten in step order so the split halves are early and late draws."""
    t_ = int(np.ceil(np.nanmax(tau)))
    return sampler.get_chain(discard=2 * t_, thin=max(1, t_), flat=True)


def _fit_v3(lnprob, sols, best, tiny, rng, seed, nsteps, burn, max_steps, P, u1p, u2p, t, nwalkers, rho_cat, conv="v3"):
    """Decision 0098 (C1): V3_K independent ensembles, each started at a different optimum of the multi-start search (the K best
    distinct in b; repeats of the best if fewer), sampled until every ensemble is longer than 50 of its own autocorrelation times;
    converged when the rank-normalised split-R-hat across ensembles is <= 1.01 and bulk and tail ESS >= 400 for every reported
    parameter (Vehtari et al. 2021 sec. 3-4, computed with ArviZ). The thresholds are those Vehtari et al. set for >= 4 independent
    chains, which ensembles are and walkers are not (L45)."""
    import arviz as az, emcee
    nd = len(best); per = max(2 * nd + 2, nwalkers // 2)
    sols = sorted(sols, key=lambda z: -z[0]); starts = []
    for _, x in sols:
        if all(abs(x[3] - y[3]) > 0.05 for y in starts): starts.append(x)
        if len(starts) == V3_K: break
    while len(starts) < V3_K: starts.append(best)
    samplers, states = [], []
    for k, x0 in enumerate(starts):
        st = x0 + tiny * rng.standard_normal((per, nd))
        for i in range(per):
            while not np.isfinite(lnprob(st[i])): st[i] = x0 + tiny * rng.standard_normal(nd)
        sm = emcee.EnsembleSampler(per, nd, lnprob, moves=[(emcee.moves.DEMove(), 0.8), (emcee.moves.DESnookerMove(), 0.2)])
        sm.random_state = np.random.RandomState(seed * 100 + k).get_state(); samplers.append(sm); states.append(st)
    converged, rh, ess_b, ess_t, taus = False, np.inf, 0.0, 0.0, None
    v4 = conv == "v4"
    while samplers[0].iteration < max_steps:
        states = [sm.run_mcmc(st, nsteps, progress=False) for sm, st in zip(samplers, states)]
        taus = [sm.get_autocorr_time(tol=0) for sm in samplers]
        if v4:
            # decision 0103: no 50-tau precondition (that is emcee's advice for a reliable tau estimate, not a convergence test);
            # R-hat and ESS decide (Vehtari et al. 2021). Draws: second half of each ensemble, thinned by its current tau estimate.
            if not all(np.all(np.isfinite(tt)) for tt in taus): continue
            dr = [sm.get_chain(discard=sm.iteration // 2, thin=max(1, int(np.ceil(np.nanmax(tt)))), flat=True) for sm, tt in zip(samplers, taus)]
        else:
            if not all(np.all(np.isfinite(tt)) and sm.iteration > 50 * np.nanmax(tt) for sm, tt in zip(samplers, taus)): continue
            dr = [_v3_draws(sm, tt) for sm, tt in zip(samplers, taus)]
        n = min(len(d) for d in dr)
        if n < 50: continue
        arr = np.stack([d[-n:][:, V3_PARAMS] for d in dr])                    # (chains, draws, params)
        rh = max(float(az.rhat(arr[:, :, j], method="rank")) for j in range(arr.shape[2]))
        ess_b = min(float(az.ess(arr[:, :, j], method="bulk")) for j in range(arr.shape[2]))
        ess_t = min(float(az.ess(arr[:, :, j], method="tail", prob=(0.05, 0.95))) for j in range(arr.shape[2]))   # Vehtari 2021: 5% and 95% quantiles
        if rh <= 1.01 and ess_b >= 400 and ess_t >= 400: converged = True; break
    ok = taus is not None and all(np.all(np.isfinite(tt)) for tt in taus)
    ch = np.concatenate([_v3_draws(sm, tt) if ok else sm.get_chain(discard=sm.iteration // 2, flat=True) for sm, tt in zip(samplers, taus or [None] * V3_K)])
    out = _summarise(ch, P, u1p, u2p, t, rho_cat)
    out.update(sampler=f"emcee {V3_K} ensembles x {per} walkers x {samplers[0].iteration} steps", converged=converged,
               autocorr_steps=float(max(np.nanmax(tt) for tt in taus)) if ok else None, rhat_max=rh, ess_min=min(ess_b, ess_t),
               ess_bulk=ess_b, ess_tail=ess_t, n_distinct_starts=len({round(float(x[3]), 2) for x in starts}),
               acceptance=float(np.mean([np.mean(sm.acceptance_fraction) for sm in samplers])),
               convergence_rule=("0103 (K=4 ensembles, no 50-tau precondition, max 100,000 steps; " if conv == "v4" else "0098 (K=4 ensembles, ")
               + "rank-normalised split-R-hat <= 1.01, bulk and tail ESS >= 400; ArviZ)")
    return out


def _summarise(ch, P, u1p, u2p, t, rho_cat):
    """Posterior summary from flat samples (same quantities and rules as the single-ensemble path in fit)."""
    rp_, b_, lrho_ = ch[:, 2], ch[:, 3], ch[:, 4]
    Pp = P + ch[:, 1]; a = _a_rs(10 ** lrho_, Pp)
    sin_i = np.sqrt(1 - (b_ / a) ** 2)
    t14 = Pp / np.pi * np.arcsin(np.clip(np.sqrt(np.clip((1 + rp_) ** 2 - b_ ** 2, 0, None)) / (a * sin_i), 0, 1)) * 24
    q = lambda v: [float(np.percentile(v, 50)), float(np.percentile(v, 16)), float(np.percentile(v, 84))]
    out = dict(n_points=int(len(t)), rp_rs=q(rp_), b=q(b_), rho_star_cgs=q(10 ** lrho_), t14_h=q(t14), a_rs=q(a),
               p_grazing=float(np.mean(b_ + rp_ > 1)), ld_prior=[u1p, u2p])
    out["b_95"] = [float(np.percentile(b_, 2.5)), float(np.percentile(b_, 97.5))]
    out["b_constrained"] = bool(out["b_95"][0] > 0.05)
    if not out["b_constrained"]:
        out["b_note"] = f"b not constrained from below: b < {out['b_95'][1]:.2f} (97.5%); density depends on b and is a range"
    out["rho_95"] = [float(np.percentile(10 ** lrho_, 2.5)), float(np.percentile(10 ** lrho_, 97.5))]
    if rho_cat:
        ratio = 10 ** lrho_ / rho_cat; out["rho_ratio"] = q(ratio)
        out["rho_ratio_95"] = [float(np.percentile(ratio, 2.5)), float(np.percentile(ratio, 97.5))]
    return out


def fit(t, r, sig, P, t0, dur_d, depth, teff=5700.0, rho_cat=None, nwalkers=48, nsteps=2000, burn=1000, exp_min=10.0, seed=1, max_steps=40000, conv=None, prior=None):
    """t in days (BTJD), r = relative flux - 1, sig errors. Returns a dict of posterior summaries."""
    import emcee
    t = np.asarray(t, float); r = np.asarray(r, float); sig = np.asarray(sig, float)
    ph = ((t - t0) / P + 0.5) % 1 - 0.5
    m = np.abs(ph * P) < 3 * dur_d
    t, r, sig = t[m], r[m], sig[m]
    if len(t) < 30: return dict(error=f"only {len(t)} points near transit")
    u1p, u2p = _ld(teff); exp_d = exp_min / 1440.0
    rp0 = float(np.sqrt(max(depth, 1e-6)))
    rho0 = 3 * np.pi / (G_CGS * (P * 86400) ** 2) * (P / (np.pi * dur_d)) ** 3          # b = 0, Rp << R* (Seager & Mallen-Ornelas 2003)
    lrho0 = float(np.log10(np.clip(rho0, 1e-3, 1e3)))
    nep = max(1.0, (t.max() - t.min()) / P)
    lns = float(np.log(np.median(sig)))

    def lnprob(x):
        t0_, dP, rp, b, lrho, q1, q2, lnj = x
        if prior == "0110":   # decision 0110: physical ranges, the same priors the simulations (C1) draw from
            if not (PRIOR_0110["rp"][0] < rp < PRIOR_0110["rp"][1] and 0 <= b < 1 + rp and PRIOR_0110["lrho"][0] < lrho < PRIOR_0110["lrho"][1]
                    and 0 < q1 < 1 and 0 < q2 < 1 and lns + PRIOR_0110["lnj_rel"][0] < lnj < lns + PRIOR_0110["lnj_rel"][1]): return -np.inf
        elif not (0 < rp < 0.5 and 0 <= b < 1 + rp and -3 < lrho < 3 and 0 < q1 < 1 and 0 < q2 < 1 and -15 < lnj < -2): return -np.inf
        if abs(t0_ - t0) > dur_d or abs(dP) > dur_d / nep: return -np.inf
        u1, u2 = 2 * np.sqrt(q1) * q2, np.sqrt(q1) * (1 - 2 * q2)
        lp = -0.5 * (((u1 - u1p) / 0.1) ** 2 + ((u2 - u2p) / 0.1) ** 2)
        try: mod, a, _ = _model(x, t, P, exp_d)
        except Exception: return -np.inf
        if a <= 1 + rp: return -np.inf
        s2 = sig ** 2 + np.exp(2 * lnj)
        return lp - 0.5 * np.sum((r - mod) ** 2 / s2 + np.log(s2))

    rng = np.random.default_rng(seed)
    q1p = (u1p + u2p) ** 2; q2p = u1p / (2 * (u1p + u2p))
    if prior == "0110":
        rp0 = float(np.clip(rp0, PRIOR_0110["rp"][0] * 1.05, PRIOR_0110["rp"][1] * 0.95)); lrho0 = float(np.clip(lrho0, PRIOR_0110["lrho"][0] + 0.05, PRIOR_0110["lrho"][1] - 0.05))
    p0 = np.array([t0, 0.0, rp0, 0.3, lrho0, q1p, q2p, np.log(np.median(sig) * 0.1)])
    scale = np.array([dur_d * 0.02, dur_d * 0.002 / nep, rp0 * 0.05, 0.1, 0.1, 0.05, 0.05, 0.5])
    # Start: maximum a posteriori from a multi-start optimisation over the geometry (b in 0..1.1 and Rp/R* up to 3x the box
    # estimate, so a grazing solution is found if it is the better one), then walkers in a tight ball around it. A wide walker
    # start left 2 of 48 walkers stranded in a low-probability grazing mode (tests 2026-12-23), which biased p_grazing and
    # inflated the autocorrelation time.
    from scipy.optimize import minimize
    best, bestv, sols = None, -np.inf, []
    for b_try in (0.1, 0.4, 0.7, 0.9, 1.0):
        for rp_mult in (1.0, 1.5, 2.5):
            x0 = p0.copy(); x0[3] = min(b_try, 0.99 * (1 + rp0 * rp_mult)); x0[2] = rp0 * rp_mult
            if not np.isfinite(lnprob(x0)): continue
            r_ = minimize(lambda x: -lnprob(x), x0, method="Nelder-Mead", options=dict(maxiter=4000, xatol=1e-7, fatol=1e-3))
            if np.isfinite(-r_.fun): sols.append((-r_.fun, r_.x))
            if np.isfinite(-r_.fun) and -r_.fun > bestv: best, bestv = r_.x, -r_.fun
    if best is None: return dict(error="no finite starting point")
    tiny = np.array([1e-4 * dur_d, 1e-6 * dur_d / nep, 1e-3 * rp0, 1e-3, 1e-3, 1e-3, 1e-3, 1e-2])
    start = best + tiny * rng.standard_normal((nwalkers, len(p0)))
    for i in range(nwalkers):
        while not np.isfinite(lnprob(start[i])): start[i] = best + tiny * rng.standard_normal(len(p0))
    # Convergence as in the emcee documentation (Foreman-Mackey et al. 2013, "Autocorrelation analysis"): sample in blocks of
    # `nsteps` until the chain is longer than 50 integrated autocorrelation times and the estimate changed by < 1%, up to max_steps.
    # Differential-evolution moves (Ter Braak 2006; Nelson et al. 2014; emcee 3 docs "Moves") mix far faster than the default
    # stretch move on the strongly correlated b / Rp/R* / density posterior of a transit (tau ~ 900-2200 steps with stretch).
    if conv in ("v3", "v4"):
        return _fit_v3(lnprob, sols, best, tiny, rng, seed, nsteps, burn, max(max_steps, V4_MAX_STEPS) if conv == "v4" else max_steps, P, u1p, u2p, t, nwalkers, rho_cat, conv)
    sampler = emcee.EnsembleSampler(nwalkers, len(p0), lnprob, moves=[(emcee.moves.DEMove(), 0.8), (emcee.moves.DESnookerMove(), 0.2)])
    sampler.random_state = np.random.RandomState(seed).get_state()     # reproducible: same data and seed give the same chain
    state, old_tau, converged, tau = start, np.inf, False, np.full(len(p0), np.nan)
    while sampler.iteration < max_steps:
        state = sampler.run_mcmc(state, nsteps, progress=False)
        tau = sampler.get_autocorr_time(tol=0)
        if np.all(np.isfinite(tau)) and np.all(sampler.iteration > 50 * tau) and np.all(np.abs(old_tau - tau) / tau < 0.01):
            converged = True; break
        if conv == "v2" and np.all(np.isfinite(tau)) and np.all(sampler.iteration > 50 * tau):
            # decision 0089: N > 50 tau plus split-Rhat <= 1.01 and bulk ESS >= 400 (Vehtari et al. 2021 §3-4) replace the
            # "tau changed < 1%" clause, which noise in the tau estimate alone keeps failing on well-mixed chains
            rh, es = _split_rhat_ess(sampler.get_chain(discard=int(2 * np.nanmax(tau))), tau)
            if rh <= 1.01 and es >= 400: converged = True; break
        old_tau = tau
    burn = int(max(burn, 2 * np.nanmax(tau))) if np.all(np.isfinite(tau)) else max(burn, sampler.iteration // 2)
    ch = sampler.get_chain(discard=burn, thin=max(1, int(np.nanmin(tau) / 2)) if np.all(np.isfinite(tau)) else 1, flat=True)
    rp_, b_, lrho_ = ch[:, 2], ch[:, 3], ch[:, 4]
    Pp = P + ch[:, 1]; a = _a_rs(10 ** lrho_, Pp)
    sin_i = np.sqrt(1 - (b_ / a) ** 2)
    t14 = Pp / np.pi * np.arcsin(np.clip(np.sqrt(np.clip((1 + rp_) ** 2 - b_ ** 2, 0, None)) / (a * sin_i), 0, 1)) * 24
    q = lambda v: [float(np.percentile(v, 50)), float(np.percentile(v, 16)), float(np.percentile(v, 84))]
    out = dict(n_points=int(len(t)), rp_rs=q(rp_), b=q(b_), rho_star_cgs=q(10 ** lrho_), t14_h=q(t14), a_rs=q(a),
               p_grazing=float(np.mean(b_ + rp_ > 1)), acceptance=float(np.mean(sampler.acceptance_fraction)),
               ld_prior=[u1p, u2p], sampler=f"emcee {nwalkers} walkers x {sampler.iteration} steps, burn {burn}",
               converged=converged, autocorr_steps=float(np.nanmax(tau)) if np.any(np.isfinite(tau)) else None,
               convergence_rule="0089 (50 tau, split-Rhat <= 1.01, ESS >= 400)" if conv == "v2" else "emcee docs (50 tau, tau stable to 1%)")
    if np.all(np.isfinite(tau)):
        rh, es = _split_rhat_ess(sampler.get_chain(discard=int(2 * np.nanmax(tau))), tau); out.update(rhat_max=rh, ess_min=es)
    # Identifiability (research R2; profile likelihood 2026-12-23): when ingress is not resolved the likelihood is flat in b from 0
    # up to some b_max (Carter et al. 2008 eq. 22), and a uniform b prior puts the posterior median near b_max/2 whatever the
    # truth. Then b is reported as an upper limit, and density, which scales as (1-b^2)^1.5 at fixed duration (Carter Table 2),
    # as a range, not as a point to test against the catalogue.
    out["b_95"] = [float(np.percentile(b_, 2.5)), float(np.percentile(b_, 97.5))]
    out["b_constrained"] = bool(out["b_95"][0] > 0.05)
    if not out["b_constrained"]:
        out["b_note"] = f"b not constrained from below: b < {out['b_95'][1]:.2f} (97.5%); density depends on b and is a range"
    out["rho_95"] = [float(np.percentile(10 ** lrho_, 2.5)), float(np.percentile(10 ** lrho_, 97.5))]
    if rho_cat:
        ratio = 10 ** lrho_ / rho_cat; out["rho_ratio"] = q(ratio)
        out["rho_ratio_95"] = [float(np.percentile(ratio, 2.5)), float(np.percentile(ratio, 97.5))]
    return out
