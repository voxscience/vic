"""Threshold study (council improvement 2; decision 0004).

The detection thresholds (SNR >= 7.3 and SDE >= 8 to keep searching; SNR >= 9 and SDE >= 10 for a candidate) were
inherited, not measured. Since migration 0004 every truth copy records its strongest first-pass periodogram peak
even when it falls below the thresholds:
  - injections.peak_* with peak_match = 1 when the peak is the injected period (or 1/2, 2x)   -> recoverable planets
  - nullpeaks (inverted and scrambled copies, known objects masked)                            -> the noise floor
For a grid of (SNR, SDE) thresholds this reports the share of injected planets whose own peak passes, and the share
of null copies whose top peak passes (the false-alarm rate per star), overall and by baseline (one year or less vs
longer), because SDE falls when sparse multi-year coverage spreads the periodogram.

A threshold change is proposed only where recovery rises while the null pass rate stays at or below the current
rate; it then goes through tools/gate.py and a decision log entry like any scientific change.
Production data only (runs.kind in ('hunt','gate'), dev = 0). Writes state/thresholds/grid.ecsv and summary.json."""
import sys, json, pathlib, sqlite3, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vic.config import SNR_THRESHOLD, SDE_THRESHOLD, CAND_SNR, CAND_SDE, STATE
from vic.formats import ecsv

OUT = STATE / "thresholds"; OUT.mkdir(parents=True, exist_ok=True)
c = sqlite3.connect(STATE / "vic.db", timeout=60)
PROD = ("run_id IN (SELECT run_id FROM runs WHERE dev = 0 AND kind IN ('hunt','gate') "
        "AND COALESCE(note, '') NOT LIKE '%trial:%')")   # trial gates use uncommitted settings
inj = np.array(c.execute(f"""SELECT i.peak_snr, i.peak_sde, i.peak_match, r.baseline_d FROM injections i
                             LEFT JOIN results r ON r.tic = i.tic WHERE i.peak_snr IS NOT NULL AND i.{PROD}""").fetchall(), float)
nul = np.array(c.execute(f"SELECT peak_snr, peak_sde, baseline_d FROM nullpeaks WHERE {PROD}").fetchall(), float)
print(f"injections with peaks: {len(inj)}   null copies: {len(nul)}")
if len(inj) < 50 or len(nul) < 50:
    print("not enough data yet (need 50 of each); the hunt adds about 3% of stars per method")
    (OUT / "summary.json").write_text(json.dumps(dict(status="insufficient data", n_inj=len(inj), n_null=len(nul)), indent=1))
    sys.exit(0)

def rates(snr_t, sde_t, sel_i, sel_n):
    i, n = inj[sel_i], nul[sel_n]
    rec = float(((i[:, 2] == 1) & (i[:, 0] >= snr_t) & (i[:, 1] >= sde_t)).mean()) if len(i) else np.nan
    fa = float(((n[:, 0] >= snr_t) & (n[:, 1] >= sde_t)).mean()) if len(n) else np.nan
    return rec, fa, len(i), len(n)

groups = {"all": (np.ones(len(inj), bool), np.ones(len(nul), bool)),
          "baseline_le_1yr": (inj[:, 3] <= 365, nul[:, 2] <= 365),
          "baseline_gt_1yr": (inj[:, 3] > 365, nul[:, 2] > 365)}
rows = []
for g, (si, sn) in groups.items():
    for snr_t in np.arange(6.0, 12.01, 0.5):
        for sde_t in np.arange(5.0, 12.01, 0.5):
            rec, fa, ni, nn = rates(snr_t, sde_t, si, sn)
            rows.append(dict(group=g, snr_threshold=round(snr_t, 1), sde_threshold=round(sde_t, 1),
                             recovery=rec, null_pass_rate=fa, n_injections=ni, n_null=nn))
ecsv(OUT / "grid.ecsv", rows, meta=dict(note="recovery = injected planets whose strongest first-pass peak is the injected "
                                             "period and passes both thresholds; null_pass_rate = null copies whose top peak passes"))
summary = {}
for g, (si, sn) in groups.items():
    cur = rates(SNR_THRESHOLD, SDE_THRESHOLD, si, sn); cand = rates(CAND_SNR, CAND_SDE, si, sn)
    best = max((r for r in rows if r["group"] == g and r["null_pass_rate"] <= cur[1] and np.isfinite(r["recovery"])),
               key=lambda r: (r["recovery"], r["sde_threshold"], r["snr_threshold"]), default=None)
    summary[g] = dict(n_inj=cur[2], n_null=cur[3], search_threshold=dict(snr=SNR_THRESHOLD, sde=SDE_THRESHOLD, recovery=cur[0], null_pass=cur[1]),
                      candidate_threshold=dict(snr=CAND_SNR, sde=CAND_SDE, recovery=cand[0], null_pass=cand[1]),
                      best_at_same_or_lower_null_rate=best)
(OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
print(json.dumps(summary, indent=1, default=float))
