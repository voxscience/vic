"""LEO-Vetter (Kunimoto et al.; github.com/mkunimoto/LEO-vetter, GPL-3.0) flux metrics, computed in SHADOW: stored in
leo_metrics for every TCE and never used to accept or reject anything (Phase 1). Runs in separate CPU processes."""
import json, os, signal, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from .db import now

FA = ("weak", "invalid_transits", "bad_shape", "non_unique", "chases", "dmm", "single_event", "bad_fit", "sinusoidal",
      "unphysical_duration", "asymmetric", "chi", "data_gapped")
FP = ("odd_even", "vshaped", "large", "secondary")
TIMEOUT_S = 180
NOISE_CAP = 2.0      # decision 0100: weight 1/4 of a typical sector (inverse-variance), fixed before any population result

def star_dict(rad, teff):
    """Main-sequence star as in analyze.stellar, 10% errors; approximate TESS limb darkening as in truth.py."""
    from .truth import _TEFF, _U1, _U2
    tc = float(np.clip(teff, 3000, 7000)); mass = rad if rad < 1.5 else 1.2
    return dict(rad=rad, e_rad=0.1 * rad, mass=mass, e_mass=0.1 * mass, rho=mass / rad**3, Teff=float(teff), e_Teff=150.0,   # solar units
                u1=float(np.interp(tc, _TEFF, _U1)), u2=float(np.interp(tc, _TEFF, _U2)))

def compute(tic, rank, t, r, sig, P, t0, D, star):
    """(metrics, false-alarm flag, false-positive flag, [reasons]). Flux is the detrended, 10-minute-binned light curve the search used."""
    import warnings; warnings.filterwarnings("ignore")
    from leo_vetter.main import TCELightCurve
    from leo_vetter import thresholds as T
    t, r, sig = np.asarray(t, float), np.asarray(r, float), np.asarray(sig, float)
    from .config import SWITCHES
    if SWITCHES.get("leo_noise_0100"):
        # decision 0100: LEO-Vetter scales every single-transit SNR by one global white noise (main.get_SES_MES: sig_w is the
        # weighted std of the whole light curve), so a sector several times noisier than the rest turns its ordinary scatter
        # into large single-event SNRs (TOI-421.02: one sector at 1181 ppm per 10 min against ~330 elsewhere gave SES -9.8 and
        # -5.9 and failed CHI). LEO is given only sectors whose noise is within NOISE_CAP of the star's median sector noise;
        # a sector above it carries under 1/NOISE_CAP**2 of a typical sector's weight in Vic's weighted search.
        lv = np.unique(sig[np.isfinite(sig) & (sig > 0)])
        if len(lv) > 1:
            keep = sig <= NOISE_CAP * np.median(lv)
            if keep.sum() >= 100: t, r, sig = t[keep], r[keep], sig[keep]
    f = 1.0 + r
    tlc = TCELightCurve(tic, t, f, f, sig, P, t0, D, planetno=rank)
    tlc.compute_flux_metrics(star, verbose=False)
    if SWITCHES.get("leo_noise_0100") and not np.isfinite(tlc.metrics.get("transit_aic", np.nan)):
        _fixed_b_fallback(tlc, star)
    m = {k: (float(v) if np.ndim(v) == 0 else None) for k, v in tlc.metrics.items()}
    hit = {case: [n for n in names if bool(getattr(T, n)(m, T._default_thresholds)[0])] for case, names in (("FA", FA), ("FP", FP))}
    return m, bool(hit["FA"]), bool(hit["FP"]), [f"FA:{n}" for n in hit["FA"]] + [f"FP:{n}" for n in hit["FP"]]

def _fixed_b_fallback(tlc, star):
    """Decision 0100 (b): when LEO-Vetter's free-b transit fit does not converge (lmfit stops at its evaluation limit; seen for a
    near-grazing small planet, TOI-421.02, b = 0.94 in the archive), its bad_fit test fails the signal for a failed optimiser, not
    for a bad fit. Use instead the best of the same model with b held at 0.1, 0.3, 0.5, 0.7 or 0.9 (LEO's own starting grid),
    which has one free parameter fewer, so its chi-square and AIC against the straight line are conservative. Vic's own code
    calling LEO-Vetter's public model; marked transit_fit_fallback = 1 in the stored metrics."""
    from lmfit import minimize
    from leo_vetter.models import TransitModel
    if not (tlc.dep > 0): return
    sel = tlc.fit_tran; best = None
    for b in (0.1, 0.3, 0.5, 0.7, 0.9):
        rp = np.sqrt(tlc.dep); sn = np.sin(tlc.dur * np.pi / tlc.per) ** 2
        tm = TransitModel(tlc.per, tlc.epo, rp, np.sqrt(((1 + rp) ** 2 - b ** 2 * (1 - sn)) / sn), b, star["u1"], star["u2"], tlc.zpt)
        tm.params["per"].set(min=0.9 * tlc.per, max=1.1 * tlc.per); tm.params["epo"].set(min=tlc.epo - 0.1 * tlc.per, max=tlc.epo + 0.1 * tlc.per)
        tm.params["b"].vary = False; tm.params["RpRs"].max = 1
        fit = minimize(tm.residual, tm.params, args=(tlc.time[sel], tlc.flux[sel], tlc.flux_err[sel]))
        if fit.success and (best is None or fit.redchi < best.redchi): best = fit
    if best is None: return
    tlc.metrics["transit_chisqr"] = best.redchi; tlc.metrics["transit_aic"] = best.aic; tlc.metrics["transit_fit_fallback"] = 1.0
    for k in ("per", "epo", "RpRs", "aRs", "b", "zpt"): tlc.metrics[f"transit_{k}"] = best.params[k].value


def _alarm(*_): raise TimeoutError(f"LEO metrics took longer than {TIMEOUT_S} s")

def _job(args):
    t_start = time.time()
    if hasattr(signal, "SIGALRM"): signal.signal(signal.SIGALRM, _alarm); signal.alarm(TIMEOUT_S)
    try:
        m, fa, fp, why = compute(*args)
        return dict(fa=int(fa), fp=int(fp), reasons=",".join(why), metrics=json.dumps(m), error=None, seconds=time.time() - t_start)
    except Exception as e:
        return dict(fa=None, fp=None, reasons=None, metrics=None, error=f"{type(e).__name__}: {e}"[:300], seconds=time.time() - t_start)
    finally:
        if hasattr(signal, "SIGALRM"): signal.alarm(0)

def _init():
    signal.signal(signal.SIGTERM, signal.SIG_DFL); signal.signal(signal.SIGINT, signal.SIG_IGN)
    for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[k] = "1"
    os.dup2(os.open(os.devnull, os.O_WRONLY), 1)         # LEO prints every failed fit
    try: os.nice(10)
    except (AttributeError, OSError): pass

def save(c, tce_id, res):
    import importlib.metadata as md
    c.execute("INSERT OR REPLACE INTO leo_metrics(tce_id, fa, fp, reasons, metrics, error, seconds, version, utc) VALUES(?,?,?,?,?,?,?,?,?)",
              (tce_id, res["fa"], res["fp"], res["reasons"], res["metrics"], res["error"], res["seconds"], md.version("leo-vetter"), now()))

class Pool:
    """Background LEO workers; drain() writes finished results. With max_pending TCEs waiting, submit() waits (campaign),
    or with block=False records the TCE as skipped: shadow metrics never slow the hunt down."""
    def __init__(self, c, procs=3, max_pending=200, block=True):
        import multiprocessing as mp
        self.c, self.procs, self.max, self.pending, self.block = c, procs, max_pending, {}, block
        self._new = lambda: ProcessPoolExecutor(procs, mp_context=mp.get_context("spawn"), initializer=_init, max_tasks_per_child=2000)
        self.ex = self._new()
    def submit(self, tce_id, s, rad, teff):
        while len(self.pending) >= self.max:
            self.drain()
            if len(self.pending) < self.max: break
            if not self.block:
                return save(self.c, tce_id, dict(fa=None, fp=None, reasons=None, metrics=None, error="skipped: backlog", seconds=None))
            time.sleep(0.2)
        w = s["_work"]
        args = (s["tic"], s["rank"], w["t"], w["r"], w["sig"], s["period"], s["t0"] - 2457000.0, s["dur_h"] / 24, star_dict(rad, teff))
        try: self.pending[self.ex.submit(_job, args)] = tce_id
        except BrokenProcessPool:
            self._restart()
            try: self.pending[self.ex.submit(_job, args)] = tce_id
            except Exception as e:        # shadow metrics must never cost the search a star
                save(self.c, tce_id, dict(fa=None, fp=None, reasons=None, metrics=None, error=f"not computed: {e}"[:300], seconds=None))
    def _restart(self):
        for tid in self.pending.values():
            save(self.c, tid, dict(fa=None, fp=None, reasons=None, metrics=None, error="worker process died", seconds=None))
        self.pending = {}; self.ex.shutdown(wait=False, cancel_futures=True); self.ex = self._new()
    def drain(self, wait=False, timeout=120):
        end = time.time() + timeout
        while True:
            for f in [f for f in self.pending if f.done()]:
                if f.exception() is not None: self._restart(); break
                save(self.c, self.pending.pop(f), f.result())
            if not wait or not self.pending or time.time() > end: return len(self.pending)
            time.sleep(0.2)
    def close(self, timeout=60):
        left = self.drain(wait=True, timeout=timeout)
        self.ex.shutdown(wait=False, cancel_futures=True)
        return left
