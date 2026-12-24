"""Deep checks for every new SHORTLIST/UPDATE review, run automatically after the hourly review.

1. ExoFOP record: existing TOIs/CTOIs on the star (period alias or same epoch) and notes flagging EB/NEB/FP.
2. Independent verification (verify.py): SAP flux, inverted-light-curve noise floor, data halves, per-transit table,
   difference imaging; known objects masked.
3. TRICERATOPS FPP/NFPP (tools/fpp.py in the Python 3.11 environment), using public ExoFOP contrast curves if any.
Outcome stored in reviews.deep (JSON) and reviews.status becomes STRONG, DEMOTED, CHECK_PRIOR, CHECK_PIXELS (0077), or INCOMPLETE
when a required check (TRICERATOPS) did not produce a result; INCOMPLETE is retried daily and never packaged."""
import json, os, re, subprocess, sqlite3, pathlib, time, traceback, requests, numpy as np
from .config import CODE, STATE, TRI_PY as TRI, localize, SWITCHES
from .db import connect, now
from .analyze import stellar
from .known import load as load_known, alias
from . import verify

def exofop(tic):
    j = requests.get(f"https://exofop.ipac.caltech.edu/tess/target.php?id={tic}&json", timeout=60).json()
    notes = " ".join(str(t.get("notes", "")) + " " + str(t.get("comments", "")) for t in j.get("tois", []))
    flags = sorted(set(m.upper() for m in re.findall(r"\b(NEB|EB|FP|false positive|eclipsing binary)\b", notes, flags=re.I)))
    params = [p for p in j.get("planet_parameters", []) if p.get("per")]
    return j, notes.strip(), flags, params

PROJECT_USERS = {"bieryla", "ciardi", "deveny", "ziegler", "schwarz", "radford", "leiva"}

def prior_reports(j):
    """Community reports on this star that are not about its catalogued TOIs: CTOIs, and uploaded
    vetting/candidate summaries (e.g. 'Independent vetting summary - additional planet candidate')."""
    out = []
    tois = {t.get("toi", "").split()[-1] for t in j.get("tois", []) if t.get("toi")}
    for ct in j.get("ctois", []) or []:
        name = str(ct.get("ctoi", ""))
        if "now TOI" not in name:
            out.append(dict(kind="CTOI", who=ct.get("cuser"), date=ct.get("cdate"), what=name))
    for f in j.get("files", []) or []:
        desc = f"{f.get('fdesc', '')} {f.get('fname', '')}".lower()
        if f.get("ftype") != "Other" or f.get("fuser") in PROJECT_USERS: continue
        if not re.search(r"vetting|candidate|additional|planet", desc): continue
        if any(t and t in desc for t in tois) or re.search(r"\.01\b", desc): continue  # about the known TOI
        out.append(dict(kind="file", who=f.get("fuser"), date=f.get("fdate"), what=f.get("fdesc"), fid=f.get("fid")))
    return out

def contrast_curves(j, tic):
    """Download public ExoFOP sensitivity tables; return (csv path, filter) for the first usable one."""
    out = STATE / "imaging"; out.mkdir(exist_ok=True)
    for f in j.get("files", []):
        name = f.get("fname", "")
        if f.get("ftype") != "Image" or not (name.endswith("_sensitivity.dat") or name.endswith("_plot.tbl")): continue
        r = requests.get(f"https://exofop.ipac.caltech.edu/tess/get_file.php?id={f['fid']}", timeout=60)
        if r.status_code != 200: continue
        (out / name).write_bytes(r.content)
        rows = []
        for line in r.text.splitlines():
            parts = re.split(r"[,\s]+", line.strip())
            try:
                vals = [float(x) for x in parts if x]
            except ValueError:
                continue
            if name.endswith(".dat") and len(vals) >= 4: rows.append((vals[2], vals[3]))
            elif name.endswith(".tbl") and len(vals) == 3 and vals[0] > 0: rows.append((vals[0], vals[1]))
        if len(rows) >= 5:
            csv = out / f"cc_TIC{tic}_{pathlib.Path(name).stem}.csv"
            csv.write_text("\n".join(f"{a},{b}" for a, b in rows))
            filt = "K" if ("Kcont" in name or "Brgamma" in name or "_K" in name) else ("J" if "_J" in name else ("H" if "_H" in name else "TESS"))
            return str(csv), filt
    return None, "TESS"

def _mem_available_gb():
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemAvailable:"): return int(line.split()[1]) / 2 ** 20
    except OSError: pass
    return None

SLOT_POLL = 15        # seconds between looks for a free TRICERATOPS slot
def tri_slot():
    """Decision 0057 (P2 step 1): TRICERATOPS runs under a memory budget. A run takes one of `tri_slots` slots (file locks shared by
    every deep process) and starts only when MemAvailable is at least `tri_need_gb`; it waits up to 30 minutes, then starts anyway
    (the run has its own limit and falls back to fewer samples). The verification step before it is not limited: it is network-bound."""
    import fcntl, contextlib
    from .ops.platform import OPS
    cfg = OPS.get("deep", {}); n = max(1, int(cfg.get("tri_slots", 1))); need = float(cfg.get("tri_need_gb", 6))
    d = STATE / "triceratops" / "slots"; d.mkdir(parents=True, exist_ok=True)
    @contextlib.contextmanager
    def slot():
        t0 = time.time(); fh = None
        while fh is None:
            for i in range(n):
                f = open(d / f"slot{i}", "w")
                try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); fh = f; break
                except OSError: f.close()
            else: time.sleep(SLOT_POLL)
        while (_mem_available_gb() or need) < need and time.time() - t0 < 1800: time.sleep(30)
        try: yield time.time() - t0
        finally: fcntl.flock(fh, fcntl.LOCK_UN); fh.close()
    return slot()

def _stage1_key(fit):
    from .provenance import git_state
    return __import__("hashlib").sha256((fit + git_state()[0]).encode()).hexdigest()

def run_one(c, sid, tic, fit, pkg, known):
    f = json.loads(fit); pkg = pathlib.Path(localize(pkg)); reasons, info = [], {}; sec = {}; t = time.time()
    # Stage-1 checkpoint (decision 0057): ExoFOP + verification results are kept in state/deep_stage1/<signal>.json, so a lead whose TRICERATOPS
    # failed (INCOMPLETE, retried daily) does not download and verify again. Valid only for the same fit and the same code commit.
    ck = STATE / "deep_stage1" / f"{sid}.json"; ck.parent.mkdir(exist_ok=True); key = _stage1_key(fit)
    try: s1 = json.load(open(ck)) if ck.exists() else None
    except (OSError, ValueError): s1 = None
    if s1 and s1.get("key") == key:
        reasons, info, j = s1["reasons"], s1["info"], s1["exofop"]; sec = dict(s1.get("seconds", {}), stage1_reused=True)
        return _stage2(c, sid, tic, pkg, reasons, info, j, sec)
    j, notes, flags, params = exofop(tic); sec["exofop"] = round(time.time() - t, 1); t = time.time()
    info["exofop_notes"] = notes; info["exofop_flags"] = flags
    for p in params:
        try: kp, ke = float(p["per"]), float(p["epoch"] or "nan")
        except (TypeError, ValueError): continue
        a = alias(f["period"], kp, tol=0.003)
        if a is not None:
            reasons.append(f"ExoFOP lists {p.get('name')} at P={kp:.5f} ({a or 'same period'})")
    if flags: reasons.append(f"ExoFOP notes mention {', '.join(flags)}: {notes[:200]}")
    info["prior_reports"] = prior_reports(j)
    ra, dec, sectors, rad, teff = c.execute("select ra,dec,sectors,rad,teff from targets where tic=?", (tic,)).fetchone()   # not "sec": that is the timings dict
    rho = stellar({}, dict(rad=rad, teff=teff))[1]
    mk = []
    for k in known.get(tic, []):
        try: kp, ke, kd = float(k["period"]), float(k["epoch"]), float(k["dur_h"])
        except (TypeError, ValueError): continue
        if np.isfinite(kp + ke) and alias(f["period"], kp, tol=0.01) is None:
            mk.append(dict(label=k["toi"], period=kp, epoch=ke, dur_h=kd if np.isfinite(kd) else 3.0))
    v = verify.run(tic, ra, dec, sectors, f["period"], f["epoch_btjd"], f["duration_h"] / 24, f["depth_ppm"] / 1e6, rho, pkg, mk)
    snr = (v.get("PDCSAP_FLUX_known_masked") or v["PDCSAP_FLUX"])["snr"]
    info.update(snr=snr, noise_floor=v["inverted_max_snr"], halves=(v["first_half"]["snr"], v["second_half"]["snr"]),
                positive=f"{v['per_transit']['n_positive']}/{v['per_transit']['n']}", sap_snr=v["SAP_FLUX"]["snr"],
                diff_offset=v.get("diff_image_mean_offset_arcsec"), diff_sigma=v.get("diff_image_offset_sigma"))
    if snr < 1.3 * v["inverted_max_snr"]: reasons.append(f"SNR {snr:.1f} within 1.3x of the inverted-light-curve noise floor {v['inverted_max_snr']:.1f}")
    if min(info["halves"]) < 3: reasons.append(f"weak in one half of the data (SNR {info['halves'][0]:.1f} / {info['halves'][1]:.1f})")
    if v["per_transit"]["n"] and v["per_transit"]["n_positive"] / v["per_transit"]["n"] < 0.7: reasons.append(f"only {info['positive']} transits positive")
    if v["SAP_FLUX"]["snr"] < 0.5 * snr: reasons.append("much weaker in SAP flux than PDC flux (possible PDC artefact)")
    if SWITCHES.get("diffimg_rule_0077"):
        # decision 0077: off_target sends the lead to review (it does not demote) until the rule is calibrated; recorded always
        tm_ = c.execute("select tmag from targets where tic=?", (tic,)).fetchone()
        dv = verify.diff_verdict_v3(v.get("diff_image") or [], float(tm_[0]) if tm_ and tm_[0] is not None else None)
        info["diff_0077"] = dv
        if dv["verdict"] == "off_target": info["needs_review"] = f"difference image: {dv['why']}"
    elif (v.get("diff_image_offset_sigma") or 0) > 3: reasons.append(f"difference image offset {v['diff_image_mean_offset_arcsec']}\" ({v['diff_image_offset_sigma']} sigma)")
    sec["verify"] = round(time.time() - t, 1)
    try:
        tmp = ck.with_suffix(".tmp"); json.dump(dict(key=key, reasons=reasons, info=info, exofop=j, seconds=sec), open(tmp, "w"), default=float)
        os.replace(tmp, ck)
    except (OSError, TypeError, ValueError): pass
    return _stage2(c, sid, tic, pkg, reasons, info, j, sec)

def _stage2(c, sid, tic, pkg, reasons, info, j, sec):
    # TRICERATOPS (only if nothing above already rules the signal out)
    if not reasons and TRI.exists():
        cc, filt = contrast_curves(j, tic)
        info["contrast_curve"] = cc
        try:
            out = pkg / "triceratops_fpp.json"
            if out.exists(): out.unlink()   # never read a stale result from an earlier run
            with tri_slot() as waited:
                sec["triceratops_wait"] = round(waited, 1); t = time.time()
                try:
                    run = lambda lim: subprocess.run([str(TRI), "-u", str(CODE / "tools" / "fpp.py"), str(pkg), str(tic), cc or "none", filt, "5"],
                                       cwd=str(STATE / "triceratops"), timeout=lim, capture_output=True, text=True,
                                       # 0057: one BLAS thread and few malloc arenas per process. TRICERATOPS already runs its own
                                       # worker processes; the extra threads only reserved address space, which hit the 10 GB limit and
                                       # ended runs as "out of memory" (TIC 41313543: fails at 30k samples, runs at 1M samples this way)
                                       env=dict(os.environ, MALLOC_ARENA_MAX="2", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"))
                    try: r = run(1800)
                    except subprocess.TimeoutExpired:      # runs took 1,850-1,890 s under CPU contention (0058/0062): retry once, longer
                        info["triceratops_retry"] = "first run exceeded 1800 s; retried with 3600 s"; r = run(3600)
                finally: sec["triceratops"] = round(time.time() - t, 1)
            if not out.exists():
                tail = (r.stdout + r.stderr).strip().splitlines()
                raise RuntimeError("fpp.py produced no result: " + (tail[-1] if tail else f"exit {r.returncode}"))
            fp = json.load(open(out))
            info.update(FPP=fp["FPP_mean"], NFPP=fp["NFPP_mean"])
            if not (fp["FPP_mean"] < 0.5 and fp["NFPP_mean"] < 0.001):
                (info.setdefault("tier_notes", []) if SWITCHES.get("fpp_tier_only") else reasons).append(f"TRICERATOPS FPP {fp['FPP_mean']:.3f}, NFPP {fp['NFPP_mean']:.1e}")
        except subprocess.TimeoutExpired:
            info["FPP"] = "timed out: TRICERATOPS did not finish in 1800 s nor in a 3600-s retry (retried daily as INCOMPLETE)"
        except Exception as e:
            info["FPP"] = f"failed: {repr(e)[:120]}"
    status = final_status(reasons, info)
    info["seconds"] = sec                  # decision 0057: where each lead's time goes (directs the next P2 step)
    return status, dict(utc=now(), reasons=reasons, **info)

def final_status(reasons, info):
    """A check that did not run is not a check that passed (2026-12-14 audit: 22 packages reached the outbox with
    TRICERATOPS aborted). STRONG requires a numeric FPP and NFPP; otherwise INCOMPLETE (not packaged; retried)."""
    if reasons: return "DEMOTED"
    if info.get("prior_reports"): return "CHECK_PRIOR"
    # decision 0077: an off-target difference image is not grounds to demote until the rule is calibrated, but the lead must not
    # be packaged as STRONG either: it is held for a person to look at the pixels (CHECK_PIXELS; never packaged, never graded GOLD)
    if info.get("needs_review"): return "CHECK_PIXELS"
    ok = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and np.isfinite(v)
    if SWITCHES.get("fpp_tier_only"): return "STRONG"       # decision 0015: criterion A1 (SILVER/GOLD) judges the FPP
    if not (ok(info.get("FPP")) and ok(info.get("NFPP"))):
        info["incomplete"] = f"TRICERATOPS result missing: {str(info.get('FPP'))[:120]}"
        return "INCOMPLETE"
    return "STRONG"

_KNOWN = None
def _init():
    global _KNOWN
    _KNOWN = load_known()

def _one(row):
    """One lead in a pool process (decision 0045): same run_one as the serial path, own database connection."""
    from .ops.store import is_network_error
    sid, tic, fit, pkg = row
    try:
        return sid, tic, "ok", run_one(connect(), sid, tic, fit, pkg, _KNOWN)
    except Exception as ex:
        return sid, tic, ("net" if is_network_error(ex) else "err"), (repr(ex)[:300], traceback.format_exc()[-400:])

def _store(c, sid, tic, kind, res, run_id):
    if kind == "ok":
        status, deep = res
        c.execute("update reviews set status=?, deep=?, run_id=coalesce(?, run_id) where signal_id=?", (status, json.dumps(deep, default=float), run_id, sid))
        print(f"TIC {tic}: {status} {'; '.join(deep['reasons'])} FPP={deep.get('FPP')}", flush=True)
    elif kind == "net":                   # deep stays null: the next hourly review tries it again
        print("deep checks postponed (network)", tic, res[0], flush=True)
    else:
        c.execute("update reviews set deep=? where signal_id=?", (json.dumps(dict(error=res[1])), sid))
        print("deep error", tic, res[1].strip().splitlines()[-1] if res[1].strip() else res[0], flush=True)

def run(run_id=None, beat=lambda *a, **k: None, stopping=lambda: False):
    c = connect()
    try: c.execute("ALTER TABLE reviews ADD COLUMN deep TEXT")
    except Exception: pass
    (STATE / "triceratops").mkdir(exist_ok=True)
    rows = c.execute("select r.signal_id, r.tic, r.fit, r.package from reviews r left join signals s on s.id=r.signal_id where r.package is not null and ("
                     "(r.status in ('SHORTLIST','UPDATE') and r.deep is null) or "
                     "(r.status = 'INCOMPLETE' and coalesce(json_extract(r.deep, '$.utc'), '') < "
                     "strftime('%Y-%m-%dT%H:%M:%SZ', 'now', '-1 day'))) "      # INCOMPLETE: retry daily
                     "order by r.status = 'INCOMPLETE', coalesce(s.snr, 0) desc").fetchall()   # new leads first, strongest first
    from .ops.platform import OPS
    workers = max(1, int(OPS.get("deep", {}).get("workers", 1)))
    print(f"deep checks on {len(rows)} new leads, {workers} at a time", flush=True)
    if workers == 1 or len(rows) < 2:
        _init()
        for row in rows:
            if stopping(): print("stop requested", flush=True); return
            beat(f"deep checks TIC {row[1]}", force=True)
            _store(c, *_one(row), run_id)
        return
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
    pool = ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn"), initializer=_init)
    it, live = iter(rows), {}
    try:
        def submit():
            row = next(it, None)
            if row is not None: live[pool.submit(_one, row)] = row
        for _ in range(workers): submit()
        while live:
            done, _ = wait(live, timeout=60, return_when=FIRST_COMPLETED)
            if stopping(): print("stop requested", flush=True); return
            for f in done:
                row = live.pop(f)
                beat(f"deep checks TIC {row[1]}", force=True)
                _store(c, *f.result(), run_id)
                submit()
    finally:                              # never leave a pool process behind (2026-12-21: orphaned bench processes)
        procs = list((pool._processes or {}).values())
        if not live: pool.shutdown(wait=True)
        else:
            pool.shutdown(wait=False, cancel_futures=True)
            for p in procs:
                if p.is_alive(): p.terminate()
        for p in procs: p.join(10)

if __name__ == "__main__":
    run()
