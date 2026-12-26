"""Specific causes for known planets the search does not keep (trust test A1, decision 0060). Diagnostic only: nothing here
changes a search result.

cause(d, sigs, P, cand_snr, cand_sde) -> dict(cause=<one line with the numbers and the rule that applied>, **numbers)
  found at P (or 1/2, 2x):  LONG track | self-demotion (a later signal repeated it after masking) | the flags and the values
                            behind them | SNR / SDE against the CANDIDATE limits
  not found:                period outside the searched range | fewer transits in the data than required | best box SNR
                            at the known period (epoch scanned) against the search's stop limit | search slots used up
"""
import numpy as np
from .config import PMIN_D, PMAX_D, SNR_THRESHOLD, SDE_THRESHOLD, MAX_SIGNALS, CAND_MIN_TRANSITS, SWITCHES, PINK_SNR, PINK_SDE, PINK_ALONE, PINK_FILL


def _alias(P, P0, tol=0.01):
    return next((n for n in (1, 0.5, 2) if abs(P / (P0 * n) - 1) < tol), None)


def scan(t, r, w, P, durations_h=(1, 2, 3, 5, 8)):
    """Best box SNR at period P over all epochs (step D/3) and the listed durations. Returns snr, depth_ppm, dur_h, n_transits."""
    best = dict(snr=0.0, depth_ppm=None, dur_h=None, n_transits=0)
    if len(t) < 50 or not np.isfinite(P) or P <= 0: return best
    y = r - np.average(r, weights=w); W, WY = w.sum(), (w * y).sum()
    for Dh in durations_h:
        D = Dh / 24
        if D > 0.15 * P: continue
        nb = max(int(np.ceil(P / (D / 3))), 3)
        k = np.floor(((t - t.min()) % P) / P * nb).astype(int) % nb
        sw, swy = np.bincount(k, w, nb), np.bincount(k, w * y, nb)
        a = sw + np.roll(sw, -1) + np.roll(sw, -2); cc = swy + np.roll(swy, -1) + np.roll(swy, -2)
        ok = (a > 0) & (a < 0.98 * W)
        c = np.where(ok, cc - a * WY / W, 0.0)
        dchi2 = np.where(ok & (c < 0), c * c / np.where(ok, a * (1 - a / W), 1), 0.0)
        i = int(np.argmax(dchi2)); s = float(np.sqrt(dchi2[i]))
        if s > best["snr"]:
            t0 = t.min() + (i + 1.5) / nb * P
            inn = np.abs((((t - t0) / P + 0.5) % 1 - 0.5) * P) < D / 2
            depth = -c[i] / a[i] / (1 - a[i] / W)
            best = dict(snr=round(s, 2), depth_ppm=round(float(depth) * 1e6, 1), dur_h=Dh,
                        n_transits=int(len(np.unique(np.round((t[inn] - t0) / P)))))
    return best


def limit_failures(h, cand_snr, cand_sde):
    """Which part of the active CANDIDATE rule (analyze.strong_enough, decision 0013) a signal fails, with the numbers."""
    snr, pink, sde = h.get("snr") or 0, h.get("snr_pink") or 0, h.get("sde") or 0
    fill = (h.get("dur_h") or 0) / 24 / h["period"] if h.get("period") else 0
    if SWITCHES.get("pink_sde_gate") and (SWITCHES.get("leo_fa_gate_0085") or SWITCHES.get("leo_fa_gate")):   # 0085 / 0071: no SDE
        lo, alone, ign = (8.0, 20.0, ("FA:chases",)) if SWITCHES.get("leo_fa_gate_0085") else (PINK_SNR, PINK_ALONE, ())
        fa = [w for w in (h.get("leo_fa") or []) if w not in ign]
        if SWITCHES.get("leo_fa_gate_0085") and SWITCHES.get("leo_gate_0107") and not (
                SWITCHES.get("leo_gate_0111") and (h.get("ntr") or 0) < 4):   # decision 0107 (0111: only with >= 4 transits)
            fa = [w for w in fa if w not in ("FA:invalid_transits", "FA:dmm") and (pink <= 14.0 or w == "FA:unphysical_duration")]
        why = [f"duration/period {fill:.3f} > {PINK_FILL}" if fill > PINK_FILL else None]
        if not (pink > alone):
            why += [f"red-noise SNR {pink:.1f} <= {lo}" if pink <= lo else None,
                    (f"LEO-Vetter false-alarm tests: {', '.join(fa)}" if fa and pink > lo else None)]
        return [x for x in why if x]
    if SWITCHES.get("pink_sde_gate") and SWITCHES.get("uniqueness_gate"):          # decision 0068
        why = [f"duration/period {fill:.3f} > {PINK_FILL}" if fill > PINK_FILL else None]
        if not (pink > PINK_ALONE):
            why += [f"red-noise SNR {pink:.1f} <= {PINK_SNR}" if pink <= PINK_SNR else None,
                    (f"not unique (model-shift MS1-MS3: {h.get('ms')})" if h.get("unique") is False else None)]
        return [x for x in why if x]
    if SWITCHES.get("pink_sde_gate"):
        why = [f"duration/period {fill:.3f} > {PINK_FILL}" if fill > PINK_FILL else None]
        if not (pink > PINK_ALONE):
            why += [f"red-noise SNR {pink:.1f} <= {PINK_SNR}" if pink <= PINK_SNR else None, f"SDE {sde:.1f} < {PINK_SDE}" if sde < PINK_SDE else None]
        return [x for x in why if x]
    if SWITCHES.get("pink_snr_gate"): return [f"red-noise SNR {pink:.1f} <= {PINK_SNR}"] if pink <= PINK_SNR else []
    return [x for x in (f"SNR {snr:.1f} < {cand_snr}" if snr < cand_snr else None, f"SDE {sde:.1f} < {cand_sde}" if sde < cand_sde else None) if x]


def cause(d, sigs, P, cand_snr, cand_sde, res=None):
    per = [s for s in sigs if s.get("kind") == "periodic"]
    hit = [s for s in per if _alias(s["period"], P) == 1] or [s for s in per if _alias(s["period"], P)]
    if hit:
        h = hit[0]; n = _alias(h["period"], P)
        if n != 1: return dict(cause=f"found only at the {'P/2' if n == 0.5 else '2P'} alias ({h['period']:.4f} d) as {h['verdict']}",
                               found=True, verdict=h["verdict"], period=h["period"], alias=n)
        nums = dict(found=True, verdict=h["verdict"], period=h["period"], snr=h.get("snr"), snr_pink=h.get("snr_pink"),
                                sde=h.get("sde"), flags=h.get("flags") or "")
        if h["verdict"] == "LONG": return dict(cause=f"LONG track: P={h['period']:.3f} d above the short-period cap", **nums)
        if h.get("demoted_by"):
            # A2 counts only mask residuals (the same transits found again); a second dip train at another phase is binary evidence
            cls = "self-demotion" if "mask residual" in h["demoted_by"] else "second dip train (binary evidence)"
            return dict(cause=f"{cls}: {h['demoted_by']} (was CANDIDATE)", **nums)
        if h.get("flags"):
            vals = {k: h.get(k) for k in ("odd_even_sig", "odd_even_diff", "secondary_sig", "rp_re", "dur_ratio", "centroid_sig",
                                          "max_single_frac") if h.get(k) is not None}
            vs = ", ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in vals.items())
            return dict(cause=f"flags {h['flags']}" + (f" ({vs})" if vs else ""), **nums)
        why = limit_failures(h, cand_snr, cand_sde)
        return dict(cause=("below CANDIDATE limit: " + "; ".join(why)) if why else f"verdict {h['verdict']} with SNR {h.get('snr') or 0:.1f}, SDE {h.get('sde') or 0:.1f} and no flag (rule not identified)", **nums)
    t, r, w = d["t"], d["r"], 1 / d["sig"] ** 2
    base = float(t.max() - t.min()) if len(t) else 0.0
    b = scan(t, r, w, P); nums = dict(found=False, best_box=b, baseline_d=round(base, 1), n_signals=len([s for s in sigs if s.get("kind") == "periodic"]))
    if not PMIN_D <= P <= PMAX_D: return dict(cause=f"period {P:.3f} d outside the searched range {PMIN_D}-{PMAX_D} d", **nums)
    need = CAND_MIN_TRANSITS
    if b["n_transits"] < need: return dict(cause=f"{b['n_transits']} transit(s) in the data at P={P:.3f} d; {need} required", **nums)
    if b["snr"] < SNR_THRESHOLD: return dict(cause=f"too weak: best box SNR {b['snr']:.1f} at the known period (search stops below {SNR_THRESHOLD})", **nums)
    if nums["n_signals"] >= MAX_SIGNALS: return dict(cause=f"search slots used up ({MAX_SIGNALS} signals) before reaching it; box SNR {b['snr']:.1f}", **nums)
    st = (res or {}).get("stop")
    if st and st.get("reason") != "limit": return dict(cause=f"search ended at rank {st['rank']}: {st['reason']}; this planet's box SNR at its period is {b['snr']:.1f}", stop=st, **nums)
    if st: return dict(cause=f"search stopped at rank {st['rank']}: next peak (P={st['period']:.3f} d) spectrum SNR {st['snr']:.1f} < stop limit {SNR_THRESHOLD}, "
                             f"although this planet's box SNR at its period is {b['snr']:.1f}", stop=st, **nums)
    return dict(cause=f"not found although box SNR {b['snr']:.1f} >= {SNR_THRESHOLD} at the known period: peak missed by the search (SDE limit {SDE_THRESHOLD} or grid)", **nums)
