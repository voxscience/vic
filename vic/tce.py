"""Threshold-crossing events: every periodic peak above the search threshold, from real, injected, scrambled and
inverted light curves, with every vetting metric (decision 0011). Truth and real data go through one table, so any
rule can be judged by what it costs in injections and what it removes from scrambles."""
import math
from .db import now

COLS = ("rank", "period", "t0", "dur_h", "depth_ppm", "snr", "snr_pink", "sde", "ntr", "rp_re", "odd_even_sig", "odd_even_diff", "secondary_sig",
        "secondary_ppm", "max_single_frac", "min_half_snr", "centroid_sig", "var_z", "var_amp_ppm", "dur_ratio", "known", "verdict", "flags")

def _v(x):
    if x is None or isinstance(x, (str, int)): return x
    x = float(x)
    return x if math.isfinite(x) else None

def record(c, run_id, tic, source, k, signals, injection_id=None, injected=None, signal_ids=None):
    """Insert the periodic signals. injected: the signal dict that matches the injection. Returns [(tce_id, signal)]."""
    out = []
    for s in signals:
        if s.get("kind") != "periodic": continue
        rec = dict(run_id=run_id, tic=tic, source=source, k=k, signal_id=(signal_ids or {}).get(id(s)), injection_id=injection_id,
                   is_injection=int(s is injected) if source == "inject" else None, utc=now(), **{x: _v(s.get(x)) for x in COLS})
        i = c.execute(f"INSERT INTO tces({','.join(rec)}) VALUES({','.join('?' * len(rec))})", list(rec.values())).lastrowid
        out.append((i, s))
    return out
