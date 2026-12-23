"""Full-frame difference images (decision 0016 method, unchanged) for every scored package's signal that has none,
priority planets first; then inconclusive priority signals again with all visible sectors as a DIAGNOSTIC only
(written to a JSON file, never to ffi_diff, so tiers are unaffected)."""
import json, sys, time, os
assert os.environ["VIC_ROOT"] == "/var/lib/vic"
from vic.ffi_diff import connect, run, save, spoc_dv, same_period, expected_flux, MAX_SECTORS
c = connect()
cards = [v for k, v in json.load(open("/var/lib/vic/state/evidence/scorecards.json")).items()
         if isinstance(v, list) and v and isinstance(v[0], dict) and "tier" in v[0]][0]
prio = [241438, 261523, 235435]
order = {"GOLD": 0, "SILVER": 1, "BRONZE": 2}
rest = [x["signal_id"] for x in sorted(cards, key=lambda x: order[x["tier"]])]
have = {r[0] for r in c.execute("SELECT DISTINCT signal_id FROM ffi_diff WHERE source='signal'")}
todo = [s for s in dict.fromkeys(prio + rest) if s not in have]
print(len(todo), "signals without a full-frame difference image", flush=True)
def one(sid, n=MAX_SECTORS):
    tic, P, t0, dur, dep = c.execute("SELECT tic, period, t0, dur_h, depth_ppm FROM signals WHERE id=?", (sid,)).fetchone()
    ra, dec, two, tm = c.execute("SELECT ra, dec, coalesce(sectors,''), tmag FROM targets WHERE tic=?", (tic,)).fetchone()
    oth = [(p, e - 2457000, d / 24) for p, e, d in c.execute("SELECT period, t0, dur_h FROM signals WHERE tic=? AND id<>? AND period > 0", (tic, sid)) if not same_period(p, P)]
    r = run(tic, ra, dec, P, t0 - 2457000, dur / 24, oth, n_sectors=n, expect=expected_flux(dep / 1e6, tm) if dep and tm else None)
    return tic, P, two, r
for sid in todo:
    try:
        tic, P, two, r = one(sid)
        save(c, sid, tic, "signal", r, spoc_dv(tic, P) if two else None, "m3-a2-backfill"); c.commit()
        b = r["best"] or {}; print(f"{sid} TIC {tic} {r['verdict']} offset={b.get('offset_arcsec')} q={b.get('quality')} n={len(r['sectors'])}", flush=True)
    except Exception as e: print(sid, "error", repr(e)[:200], flush=True)
diag = {}
for sid in [118067, 113501, 126707, 177648]:
    try:
        tic, P, two, r = one(sid, 20)
        b = r["best"] or {}; diag[sid] = dict(tic=tic, verdict=r["verdict"], best=b, n=len(r["sectors"]))
        print(f"DIAG {sid} TIC {tic} {r['verdict']} offset={b.get('offset_arcsec')} q={b.get('quality')} n={len(r['sectors'])}", flush=True)
    except Exception as e: print("DIAG", sid, "error", repr(e)[:200], flush=True)
json.dump(diag, open("~/m3/a2/diag_allsectors.json", "w"), default=float, indent=1)
print("done", flush=True)
