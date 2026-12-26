"""Search one star: preprocess, mask known planets, iterative GPU BLS, vet, single events."""
import time, numpy as np
from .config import PMIN_D, PMAX_D, OVERSAMPLE, MAX_SIGNALS, SNR_THRESHOLD, SDE_THRESHOLD, SINGLE_SNR, DUO_SNR, DUO_WINDOW_D, CAND, CAND_SNR, CAND_SDE, SWITCHES, PINK_SNR, PINK_SDE, PINK_ALONE, PINK_FILL, PMAX_CAP_D, ALIAS_GAIN, MASK_FACTOR
from .prep import binlc, detrend, cdpp_ppm, redetrend, native
from .bls_gpu import search, sde
from .vet import refine, vet, mask, single_events, duo_events, aliases

def stellar(meta, row):
    rad = row.get("rad") or meta.get("rad") or 1.0
    teff = row.get("teff") or meta.get("teff") or 5500
    try:
        rad = float(rad); teff = float(teff)
    except (TypeError, ValueError):
        rad, teff = 1.0, 5500.0
    if not np.isfinite(rad) or rad <= 0.08: rad = 1.0
    mass = rad if rad < 1.5 else 1.2  # main-sequence approximation
    return rad, mass / rad**3, teff

def prepare(lc, row=None):
    """Bin and detrend. With [phase2] detrend_biweight_adaptive on: wotan biweight; the window is the longest of
    0.5-2.5 d that is (a) at most 3 x the longest transit this star can show at the longest searchable period
    (prep.adaptive_window, from stellar density) and (b) does not raise the residual scatter more than 10% over
    the 0.5-d window (prep.choose_window, stellar variability). Otherwise the v1 fixed 1-day running median."""
    from .config import SWITCHES
    b = binlc(lc)
    if SWITCHES.get("harmonic_prewhiten"):
        from .prep import prewhiten
        b = prewhiten(b)
    if SWITCHES.get("detrend_biweight_adaptive"):
        from .prep import adaptive_window, choose_window
        _, rho, _ = stellar(lc.get("meta", {}) if isinstance(lc, dict) else {}, row or {})
        cap = adaptive_window(rho, float(b["t"].max() - b["t"].min()), PMAX_D)
        w, _ = choose_window(b, cap)
        d = detrend(b, "biweight", w)          # replaces only the detrend step (an early return here skipped native and slow)
    else:
        d = detrend(b)
    if SWITCHES.get("detrend_biweight_adaptive") and SWITCHES.get("biweight_search_only") and len(d["t"]):
        # decision 0078: the biweight light curve is searched; the flags and false-alarm tests see the production light curve
        # (1-day median), so a detrending gain in the search does not come with fewer flags on false positives (0070 mark 1b).
        dv = detrend(b)
        d["vetlc"] = dict(dv, native=native(lc, dv)) if SWITCHES.get("native_vet") else dv
    if SWITCHES.get("native_vet") and len(d["t"]): d["native"] = native(lc, d)
    if SWITCHES.get("duotransit") and len(d["t"]): d["slow"] = detrend(b, "median", DUO_WINDOW_D)      # 1 d flattens transits of 6 h and more
    return d

def longest_stretch(t, gap_d=5.0):
    """Length in days of the longest run of data without a gap over gap_d: consecutive sectors count as one run."""
    br = np.flatnonzero(np.diff(t) > gap_d); return float(np.max(np.r_[t[br], t[-1]] - np.r_[t[0], t[br + 1]]))

def repeat_kind(P, t0, D, prev):
    """Decision 0065: a signal found again after masking an earlier one (period ratio 1/2, 1 or 2). 'residual' if its transits
    fall on the earlier signal's transits (an incomplete mask, e.g. ephemeris drift over a long baseline): no evidence against
    the earlier signal. 'second_dip' otherwise (another phase of the same period family: binary evidence). t0 in BTJD, D in days;
    prev carries period, t0 (BJD) and dur_h. Returns (kind, phase of the new epoch in units of the earlier period)."""
    Pp, tp = prev["period"], prev["t0"] - 2457000.0
    n = min((0.5, 1, 2), key=lambda k: abs(P / Pp - k))
    ph = ((t0 - tp) / Pp + 0.5) % 1 - 0.5; tol = 1.5 * max(D, prev["dur_h"] / 24) / Pp
    if SWITCHES.get("repeat_window_0108"):    # decision 0108: Robovetter DR25 window, from the EARLIER signal only, capped
        tol = min(0.25, 2.5 * (prev["dur_h"] / 24) / Pp)
    return ("residual" if n in (1, 2) and abs(ph) < tol else "second_dip"), float(ph)

def _not_binary_evidence(P, prev, ph, ag, v, tol=0.05):
    """Decision 0087b. A second dip train found at the earlier signal's period family is binary evidence only if one eclipsing
    binary could make it. (a) At half the period, the train dips twice per orbit, at phases ph and ph + 0.5; if neither falls
    under the (masked) primary, it cannot be a single secondary eclipse: an independent signal, judged on its own. (b) Otherwise
    it is binary evidence unless a planet's own occultation can explain it: implied geometric albedo with the secondary depth
    lowered by 2 sigma <= 1 (Coughlin et al. 2016 §3.3.2 albedo test, with the depth uncertainty). No albedo -> evidence stays
    (a check that did not run did not pass). Mask residuals are never exempted (0087 mark 2: binaries leave residuals too)."""
    n = min((0.5, 1, 2), key=lambda k: abs(P / prev["period"] - k))
    if n == 0.5 and min(abs(ph), abs(abs(ph) - 0.5)) > tol:
        return True
    snr = v.get("snr") or 0
    if ag is None or snr <= 0:
        return False
    return ag * max(0.0, 1 - 2 / snr) <= 1.0

def occultation_albedo(prev, depth2_ppm, rho):
    """Decision 0087 (Coughlin et al. 2016 §A.3.3, Thompson et al. 2018 'planet occultation'): geometric albedo a second dip train
    would imply if it were the occultation of the earlier signal's planet: Ag = depth2 / (Rp/a)^2 = depth2 * (a/R*)^2 / depth1, with
    a/R* from the stellar density (solar units) for a circular orbit. Ag > 1 cannot be a planet's reflected or thermal light at
    TESS wavelengths for this purpose: binary evidence. None when it cannot be computed."""
    try:
        d1, d2 = float(prev.get("depth_ppm") or 0), float(depth2_ppm or 0)
        if d1 <= 0 or d2 <= 0 or not rho or not np.isfinite(rho) or rho <= 0: return None
        a_rs = 215.032 * (float(rho) * (float(prev["period"]) / 365.25) ** 2) ** (1 / 3)
        return float(d2 * a_rs ** 2 / d1)
    except Exception: return None

LEO_0107_IGNORE = ("FA:chases", "FA:invalid_transits", "FA:dmm")   # decision 0107
LEO_0107_NOISE_MAX = 14.0                                            # decision 0107: highest gated noise signal 13.3, rounded up
LEO_0111_MIN_NTR = 4                                                 # decision 0111: 0107 relaxations need >= 4 transits


def strong_enough(snr, pink, sde_, fill=0.0, unique=None, fa_ok=None, ntr=None):
    """The CANDIDATE limit (decision 0013): the live rule, or a trial rule when its switch is on. fill: duration / period.
    unique: callable -> bool, the model-shift uniqueness test (decision 0068, switch uniqueness_gate), evaluated only when needed."""
    if SWITCHES.get("pink_sde_gate") and SWITCHES.get("leo_fa_gate_0085") and fa_ok is not None:   # decision 0085: SNR 8, chases dropped
        if SWITCHES.get("leo_gate_0107"):     # decision 0107: noise tests only where false alarms occur (SNR_red <= 14)
            if pink > 20.0:   # decision 0108: the physical-duration test at every SNR
                return fill <= PINK_FILL and (not SWITCHES.get("ud_all_snr_0108") or fa_ok(only=("FA:unphysical_duration",)))
            if SWITCHES.get("leo_gate_0111") and (ntr or 0) < LEO_0111_MIN_NTR:   # decision 0111: 2-3 transits keep the 0085 gate
                return fill <= PINK_FILL and pink > 8.0 and fa_ok(ignore=("FA:chases",))
            only = None if pink <= LEO_0107_NOISE_MAX else ("FA:unphysical_duration",)
            return fill <= PINK_FILL and pink > 8.0 and fa_ok(ignore=LEO_0107_IGNORE, only=only)
        return fill <= PINK_FILL and (pink > 20.0 or (pink > 8.0 and fa_ok(ignore=("FA:chases",))))
    if SWITCHES.get("pink_sde_gate") and SWITCHES.get("leo_fa_gate") and fa_ok is not None:     # decision 0071: no SDE
        return fill <= PINK_FILL and (pink > PINK_ALONE or (pink > PINK_SNR and fa_ok()))
    if SWITCHES.get("pink_sde_gate") and SWITCHES.get("uniqueness_gate") and unique is not None:
        return fill <= PINK_FILL and (pink > PINK_ALONE or (pink > PINK_SNR and unique()))
    if SWITCHES.get("pink_sde_gate"): return fill <= PINK_FILL and ((pink > PINK_SNR and sde_ >= PINK_SDE) or pink > PINK_ALONE)
    if SWITCHES.get("pink_snr_gate"): return pink > PINK_SNR
    return snr >= CAND_SNR and sde_ >= CAND_SDE

def _leo_why(tic, rank, look, P, t0, D, rad, teff, v):
    """LEO-Vetter test outcomes (default thresholds) on the light curve the signal was found in, computed once per signal and kept
    on the vet result; None if it could not be computed."""
    if "leo_why" not in v:
        try:
            from .leo import compute, star_dict
            dd = look.get("native") or look
            v["leo_why"] = list(compute(tic, rank, dd["t"], dd["r"], dd["sig"], P, t0, D, star_dict(rad or 1.0, teff or 5700.0))[3])
        except Exception as e:
            v["leo_why"] = None; v["leo_error"] = repr(e)[:100]
    return v["leo_why"]

def _leo_fa(tic, rank, look, P, t0, D, rad, teff, v, ignore=(), only=None):
    """Decision 0071: the LEO-Vetter false-alarm tests (default thresholds) on the light curve the signal was found in. Records the
    tests that fired; a failure to compute counts as not passed (a check that did not run did not pass)."""
    why = _leo_why(tic, rank, look, P, t0, D, rad, teff, v)
    if why is None: v["leo_fa"] = [f"error: {v.get('leo_error')}"]; return False
    v["leo_fa"] = [w for w in why if w.startswith("FA:")]
    return not [w for w in v["leo_fa"] if w not in ignore and (only is None or w in only)]

def _unique(tic, rank, look, P, t0, D, rad, teff, v):
    """Decision 0068: model-shift uniqueness (LEO-Vetter MS1-MS3, default thresholds) on the light curve the signal was found in.
    Records the metrics on the vet result; a failure to compute counts as not unique (a check that did not run did not pass)."""
    try:
        from .leo import compute, star_dict
        from leo_vetter import thresholds as T
        dd = look.get("native") or look
        m, _, _, _ = compute(tic, rank, dd["t"], dd["r"], dd["sig"], P, t0, D, star_dict(rad or 1.0, teff or 5700.0))
        bad = bool(T.non_unique(m, T._default_thresholds)[0])
        v["ms"] = {k: m.get(k) for k in ("sig_pri", "sig_ter", "sig_pos", "Fred", "FA1", "FA2")}; v["unique"] = not bad
        return not bad
    except Exception as e:
        v["unique"] = False; v["ms"] = dict(error=repr(e)[:120]); return False

def analyze(tic, d, meta, row, known, keep_work=False):
    """Returns (result_row, signals, light curve searched). d is the prepared light curve. keep_work: attach to each
    periodic signal the light curve it was found in ('_work', earlier signals masked), for the LEO shadow metrics."""
    t_start = time.time()
    tm = dict(search=0.0, refine=0.0, vet=0.0, single=0.0, duo=0.0)      # P0 stage timings (seconds)
    pc = time.perf_counter
    rad, rho, teff = stellar(meta, row)
    base = float(d["t"].max() - d["t"].min())
    res = dict(tic=tic, npts=len(d["t"]), baseline_d=base, cdpp_ppm=cdpp_ppm(d), nsignals=0)
    # Remove transits of already-known planets so we look for additional ones.
    for k in known:
        try:
            P, ep, Dh = float(k["period"]), float(k["epoch"]) - 2457000.0, float(k["dur_h"])
            if not np.isfinite(Dh): Dh = 3.0
            if np.isfinite(P + ep + Dh) and P > 0:
                d = mask(d, P, ep, max(Dh, 1.0) / 24, f=2.0)
        except (TypeError, ValueError):
            pass
    signals = []
    work = d; cap = PMAX_D
    if SWITCHES.get("pmax_stretch") and len(d["t"]): cap = float(np.clip(longest_stretch(d["t"]) / 2, 2.0, PMAX_CAP_D)); res["pmax_d"] = cap
    if len(d["t"]) < 500:
        # Known objects cover (almost) all data, e.g. a short-period eclipsing binary: nothing is left to search.
        # v2 crashed here ("zero-size array to reduction operation minimum") and retried the star three times.
        res.update(seconds=time.time() - t_start, note="masked_out", t=tm)
        return res, signals, d
    rank = long_ = rep_ = 0
    # decision 0104 (D1): 10 places as Kepler DR25 TPS (Twicken et al. 2016; the most KOIs on one star was 7), and a signal that
    # repeats an earlier period (P/2, P, 2P) does not use a place (Kepler: a signal failing the vetoes never becomes a TCE and the
    # search goes on); at most 2 x 10 searches per star.
    nmax = 10 if SWITCHES.get("search_slots_0104") else MAX_SIGNALS
    while rank - long_ - rep_ < nmax and long_ < nmax and rank < 2 * nmax:      # LONG signals do not use up the places of short ones
        if len(work["t"]) < 500:
            res["stop"] = dict(rank=rank, reason=f"{len(work['t'])} points left after masking (< 500)"); break   # record only (A1)
        rank += 1
        w = 1 / work["sig"] ** 2
        y = work["r"] - np.average(work["r"], weights=w)
        q = pc(); out = search(work["t"], y, w, rho, PMIN_D, PMAX_D, OVERSAMPLE); snr_spec, sde_spec = sde(out["power"]) if len(out["freq"]) else (None, None); tm["search"] += pc() - q
        if len(out["freq"]) == 0:
            res["stop"] = dict(rank=rank, reason="empty search grid"); break   # record only (A1)
        i = int(np.argmax(sde_spec if SWITCHES.get("sturges_detrend") else snr_spec))
        if rank == 1:   # strongest peak of the first pass, kept even below thresholds (truth meter, decision 0004)
            res["peak1"] = dict(period=float(1 / out["freq"][i]), snr=float(snr_spec[i]), sde=float(sde_spec[i]))
        # decision 0013: the red-noise SNR, known only after the fit, replaces SDE here as well
        if snr_spec[i] < SNR_THRESHOLD or (sde_spec[i] < SDE_THRESHOLD and not (SWITCHES.get("pink_snr_gate") or SWITCHES.get("pink_sde_gate"))):
            res["stop"] = dict(rank=rank, period=float(1 / out["freq"][i]), snr=float(snr_spec[i]), sde=float(sde_spec[i]), reason="limit")   # record only (A1)
            break
        P = 1 / out["freq"][i]; nb = out["nb"][i]
        D = out["dur"][i] / nb * P
        t0 = out["tmean"] + (out["start"][i] + out["dur"][i] / 2) / nb * P
        q = pc()
        P, t0, D = refine(work["t"], y, w, P, t0, D, rho)
        if SWITCHES.get("alias_check"): P, t0, D = aliases(work["t"], y, w, P, t0, D, rho, PMIN_D, min(PMAX_D, base / 1.5), ALIAS_GAIN)
        look = work
        if SWITCHES.get("masked_redetrend"):
            look = redetrend(work, P, t0, D); P, t0, D = refine(look["t"], look["r"] - np.average(look["r"], weights=w), w, P, t0, D, rho)
        tm["refine"] += pc() - q; q = pc()
        if look.get("vetlc"):                    # decision 0078
            look = look["vetlc"]
            if SWITCHES.get("masked_redetrend"): look = redetrend(look, P, t0, D)
        v = vet(look.get("native") or look, P, t0, D, rho, rad, known); tm["vet"] += pc() - q
        if SWITCHES.get("leo_variable_star"):
            # decision 0067: the v1 variable-star flag (7.1% of confirmed planets on the validation draw) is replaced by LEO-Vetter's
            # sinusoidal test (1.0%); if LEO cannot run, the v1 flag stays (a check that did not run did not pass)
            why = _leo_why(tic, rank, look, P, t0, D, rad, teff, v)
            if why is not None:
                v["flags"] = [f for f in v["flags"] if f != "variable-star"] + (["variable-star"] if "FA:sinusoidal" in why else [])
        # Same period found again after masking means the first mask didn't remove it: not a clean transit.
        for prev in signals:
            if prev["period"] and min(abs(P / prev["period"] - n) for n in (0.5, 1, 2)) < 0.002:
                kind, ph = repeat_kind(P, t0, D, prev)      # record only (A1): residual of the mask or a second dip train
                v["flags"].append("repeat-of-earlier-signal")
                ag = occultation_albedo(prev, v.get("depth_ppm"), rho)
                prev.setdefault("repeat_info", []).append(dict(period=P, kind=kind, phase=round(ph, 4), albedo=ag))
                if SWITCHES.get("search_redetrend_0097b") and (v.get("ntr") or 0) < 3:
                    pass        # 0097b: a repeat with < 3 transits is not a valid periodic signal (DR25, LEO), so it is no evidence against the earlier one
                elif SWITCHES.get("repeat_0087b") and kind == "second_dip" and _not_binary_evidence(P, prev, ph, ag, v):
                    pass        # decision 0087b: two dips per orbit, or an occultation a planet can make (2-sigma), is not binary evidence
                elif SWITCHES.get("repeat_0087") and not (kind == "second_dip" and ag is not None and ag > 1.0):
                    pass        # decision 0087: a mask residual, or a second dip a planet's own occultation can explain, demotes nothing
                elif prev["verdict"] == "CANDIDATE":
                    prev["verdict"] = "WEAK"
                    prev["demoted_by"] = (f"repeat-of-earlier-signal: P={P:.5f} d found again after masking, "
                                          + (f"on the same transits (phase {ph:+.3f}): mask residual" if kind == "residual"
                                             else f"at phase {ph:+.3f} of the earlier signal: second dip train (binary evidence)"))
                break
        if v["known"]:
            verdict = "KNOWN"
        elif strong_enough(v["snr"], v["snr_pink"], sde_spec[i], D / P, unique=lambda: _unique(tic, rank, look, P, t0, D, rad, teff, v),
                           fa_ok=lambda ignore=(), only=None: _leo_fa(tic, rank, look, P, t0, D, rad, teff, v, ignore, only),
                           ntr=v.get("ntr")) and not v["flags"]:
            # LONG (decision 0020): own track, own C and R_FA. The search itself is not cut at cap: a longer planet would come
            # back at a fraction of its period and pass as a CANDIDATE (30 d seen as 12 d in a test).
            verdict = "CANDIDATE" if P <= cap else "LONG"
        else:
            verdict = "WEAK"
        signals.append(dict(tic=tic, rank=rank, kind="periodic", period=P, t0=t0 + 2457000.0, dur_h=D * 24,
                            sde=float(sde_spec[i]), verdict=verdict, **{k: v[k] for k in v if k != "flags"},
                            flags=",".join(v["flags"]), **({"_work": work} if keep_work else {})))
        work = mask(work, P, t0, D, MASK_FACTOR); long_ += P > cap
        if SWITCHES.get("search_slots_0104") and P <= cap and "repeat-of-earlier-signal" in v["flags"]: rep_ += 1
        if SWITCHES.get("search_redetrend_0097") or (SWITCHES.get("search_redetrend_0097b") and verdict in ("CANDIDATE", "KNOWN", "LONG")):
            # 0097b: only after masking a transit-like signal; re-fitting after masking stellar variability biases the running median
            # next to every gap and makes new dips at the same period (TOI-455, TOI-6004 in the 0097 population run)
            # decision 0097 (A2): the trend was fitted with this signal's transits in it; a running median pulled down by in-transit
            # points leaves a broad false dip about half an orbit away that the next search finds (TOI-1916.01). Fit the trend again
            # to the points that remain (all found transits removed), as Wotan recommends (Hippke et al. 2019 sec. 5.4)
            work = redetrend(work, P, t0, D, MASK_FACTOR)
    res.setdefault("stop", dict(rank=rank, reason=f"signal slots used up ({rank - long_ - rep_} short, {long_} long, {rep_} repeats; max {nmax})"))   # record only (A1)
    # Lone dips: long-period planets with a single transit in the data.
    q = pc(); singles = single_events(work, SINGLE_SNR); tm["single"] += pc() - q
    for s, tc, D, dep in singles:
        if np.sqrt(max(dep, 0)) * rad * 109.1 > 16:  # deeper than any planet: eclipsing binary
            continue
        signals.append(dict(tic=tic, rank=len(signals) + 1, kind="single", period=None, t0=tc + 2457000.0,
                            dur_h=D * 24, depth_ppm=dep * 1e6, snr=s, sde=None, ntr=1,
                            rp_re=float(np.sqrt(max(dep, 0)) * rad * 109.1), odd_even_sig=None,
                            secondary_sig=None, max_single_frac=1.0, centroid_sig=None, dur_ratio=None,
                            known=None, verdict="SINGLE", flags=""))
    q = pc()
    if SWITCHES.get("duotransit") and len(d["t"]) >= 500:         # decision 0030: kind 'duo' keeps it out of every list of periodic signals
        left = d        # the periodic search meets two dips first, at some fraction of their distance, and masks them: start again from d
        for s in signals:
            if s["kind"] == "periodic" and (s["verdict"] in ("CANDIDATE", "KNOWN", "LONG") or s["ntr"] > 2 and not {"too-few-transits", "one-transit-dominates"} & set(s["flags"].split(","))):
                left = mask(left, s["period"], s["t0"] - 2457000.0, s["dur_h"] / 24)
        x = duo_events(left.get("slow") or left, DUO_SNR, rho) if len(left["t"]) >= 500 else None
        if x and np.sqrt(max(x[4], 0)) * rad * 109.1 <= 16:
            signals.append(dict(tic=tic, rank=len(signals) + 1, kind="duo", period=x[5][0], periods=x[5], t0=x[1] + 2457000.0, dur_h=x[3] * 24, depth_ppm=x[4] * 1e6,
                                snr=x[0], sde=None, ntr=2, rp_re=float(np.sqrt(max(x[4], 0)) * rad * 109.1), odd_even_sig=None, secondary_sig=None, max_single_frac=None,
                                centroid_sig=None, dur_ratio=None, known=None, verdict="DUO", flags=f"periods={len(x[5])}:{x[5][-1]:.3f}-{x[5][0]:.3f}"))
    tm["duo"] += pc() - q
    res["nsignals"] = len(signals)
    res["seconds"] = time.time() - t_start; res["t"] = tm
    return res, signals, d
