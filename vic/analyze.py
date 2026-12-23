"""Search one star: preprocess, mask known planets, iterative GPU BLS, vet, single events."""
import time, numpy as np
from .config import PMIN_D, PMAX_D, OVERSAMPLE, MAX_SIGNALS, SNR_THRESHOLD, SDE_THRESHOLD, SINGLE_SNR, DUO_SNR, DUO_WINDOW_D, CAND, CAND_SNR, CAND_SDE, SWITCHES, PINK_SNR, PINK_SDE, PINK_ALONE, PINK_FILL, PMAX_CAP_D, ALIAS_GAIN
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
    if SWITCHES.get("detrend_biweight_adaptive"):
        from .prep import adaptive_window, choose_window
        _, rho, _ = stellar(lc.get("meta", {}) if isinstance(lc, dict) else {}, row or {})
        cap = adaptive_window(rho, float(b["t"].max() - b["t"].min()), PMAX_D)
        w, _ = choose_window(b, cap)
        return detrend(b, "biweight", w)
    d = detrend(b)
    if SWITCHES.get("native_vet") and len(d["t"]): d["native"] = native(lc, d)
    if SWITCHES.get("duotransit") and len(d["t"]): d["slow"] = detrend(b, "median", DUO_WINDOW_D)      # 1 d flattens transits of 6 h and more
    return d

def longest_stretch(t, gap_d=5.0):
    """Length in days of the longest run of data without a gap over gap_d: consecutive sectors count as one run."""
    br = np.flatnonzero(np.diff(t) > gap_d); return float(np.max(np.r_[t[br], t[-1]] - np.r_[t[0], t[br + 1]]))

def strong_enough(snr, pink, sde_, fill=0.0):
    """The CANDIDATE limit (decision 0013): the live rule, or a trial rule when its switch is on. fill: duration / period."""
    if SWITCHES.get("pink_sde_gate"): return fill <= PINK_FILL and ((pink > PINK_SNR and sde_ >= PINK_SDE) or pink > PINK_ALONE)
    if SWITCHES.get("pink_snr_gate"): return pink > PINK_SNR
    return snr >= CAND_SNR and sde_ >= CAND_SDE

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
    rank = long_ = 0
    while rank - long_ < MAX_SIGNALS and long_ < MAX_SIGNALS:      # LONG signals do not use up the places of short ones
        if len(work["t"]) < 500:
            break
        rank += 1
        w = 1 / work["sig"] ** 2
        y = work["r"] - np.average(work["r"], weights=w)
        q = pc(); out = search(work["t"], y, w, rho, PMIN_D, PMAX_D, OVERSAMPLE); snr_spec, sde_spec = sde(out["power"]) if len(out["freq"]) else (None, None); tm["search"] += pc() - q
        if len(out["freq"]) == 0:
            break
        i = int(np.argmax(sde_spec if SWITCHES.get("sturges_detrend") else snr_spec))
        if rank == 1:   # strongest peak of the first pass, kept even below thresholds (truth meter, decision 0004)
            res["peak1"] = dict(period=float(1 / out["freq"][i]), snr=float(snr_spec[i]), sde=float(sde_spec[i]))
        # decision 0013: the red-noise SNR, known only after the fit, replaces SDE here as well
        if snr_spec[i] < SNR_THRESHOLD or (sde_spec[i] < SDE_THRESHOLD and not (SWITCHES.get("pink_snr_gate") or SWITCHES.get("pink_sde_gate"))):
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
        v = vet(look.get("native") or look, P, t0, D, rho, rad, known); tm["vet"] += pc() - q
        # Same period found again after masking means the first mask didn't remove it: not a clean transit.
        for prev in signals:
            if prev["period"] and min(abs(P / prev["period"] - n) for n in (0.5, 1, 2)) < 0.002:
                v["flags"].append("repeat-of-earlier-signal")
                if prev["verdict"] == "CANDIDATE": prev["verdict"] = "WEAK"
                break
        if v["known"]:
            verdict = "KNOWN"
        elif strong_enough(v["snr"], v["snr_pink"], sde_spec[i], D / P) and not v["flags"]:
            # LONG (decision 0020): own track, own C and R_FA. The search itself is not cut at cap: a longer planet would come
            # back at a fraction of its period and pass as a CANDIDATE (30 d seen as 12 d in a test).
            verdict = "CANDIDATE" if P <= cap else "LONG"
        else:
            verdict = "WEAK"
        signals.append(dict(tic=tic, rank=rank, kind="periodic", period=P, t0=t0 + 2457000.0, dur_h=D * 24,
                            sde=float(sde_spec[i]), verdict=verdict, **{k: v[k] for k in v if k != "flags"},
                            flags=",".join(v["flags"]), **({"_work": work} if keep_work else {})))
        work = mask(work, P, t0, D); long_ += P > cap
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
