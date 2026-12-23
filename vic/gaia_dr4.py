"""Gaia DR4 (2026-12-02) facts for reviewed stars (decision 0028). SHADOW: stored in the table scores (model 'gaia-dr4'), read by
nothing that decides. Sends source numbers only. A query that fails raises NetworkError: no answer is never stored as "nothing found"."""
import csv, io, json, sys, time
from .db import connect
from .ops.store import NetworkError
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"

# Circuit breaker (decision 0056): after BREAK_AFTER consecutive failed Gaia requests, every Gaia call fails at once for
# BREAK_SECONDS (callers already treat a failure as "Gaia pending", decision 0050), then one request probes again.
# Without it each review waited up to 2 tries x 60 s on every one of ~12 queries while the archive hung.
BREAK_AFTER, BREAK_SECONDS = 3, 600
import threading as _th
_BRK = dict(fails=0, until=0.0); _BRK_LOCK = _th.Lock()
def _breaker_open():
    with _BRK_LOCK: return time.time() < _BRK["until"]
def _note(ok):
    with _BRK_LOCK:
        if ok: _BRK["fails"] = 0; return
        _BRK["fails"] += 1
        if _BRK["fails"] >= BREAK_AFTER: _BRK["until"] = time.time() + BREAK_SECONDS; _BRK["fails"] = 0

def _post(q, tries, timeout):
    """CSV text of a Gaia TAP query, through the circuit breaker. Raises NetworkError when Gaia does not answer."""
    import requests
    why = "circuit open"
    for i in range(tries):
        if _breaker_open(): raise NetworkError(f"Gaia query skipped (archive failing; retried after {BREAK_SECONDS} s)")
        try:
            r = requests.post(TAP, timeout=timeout, data=dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", QUERY=q))
            if r.status_code == 200: _note(True); return r.text
            why = f"HTTP {r.status_code}"
            if r.status_code == 400 and "unknown table" not in r.text.lower(): _note(True); raise ValueError(r.text[:600])
        except (requests.RequestException, OSError) as e: why = type(e).__name__
        _note(False)
        if i < tries - 1: time.sleep(min(60, 5 * 2 ** i))
    raise NetworkError(f"Gaia query failed ({why})")

def query_csv(q, tries=2, timeout=60):
    """CSV text of a query on a fixed Gaia release (DR3 or DR4), from the answer cache when known (decision 0056: the same
    stars are reviewed in every gate). Only answers are stored, never a failure."""
    import hashlib
    if not _cache(): return _post(q, tries, timeout)
    c, lock = _cache(); key = hashlib.sha256(q.encode()).hexdigest()
    with lock: hit = c.execute("SELECT answer FROM query WHERE key=?", (key,)).fetchone()
    if hit: return hit[0]
    out = _post(q, tries, timeout)
    with lock: c.execute("INSERT OR REPLACE INTO query VALUES(?,?,?)", (key, out, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    return out

def tap(q, tries=8, timeout=300):
    import requests
    for i in range(tries):
        if _breaker_open(): raise NetworkError(f"Gaia DR4 query skipped (archive failing; retried after {BREAK_SECONDS} s)")
        try:
            r = requests.post(TAP, timeout=timeout, data=dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", QUERY=q))
            if r.status_code == 200: _note(True); return list(csv.DictReader(io.StringIO(r.text)))
            why = f"HTTP {r.status_code}"
            # During archive outages the server answers 400 "Unknown table" for tables that exist: transient, retry
            # (and in the end NetworkError, which postpones the review instead of storing ERROR).
            if r.status_code == 400 and "unknown table" not in r.text.lower(): _note(True); raise ValueError(r.text[:600])
        except (requests.RequestException, OSError) as e: why = type(e).__name__
        _note(False)
        if i < tries - 1: time.sleep(min(60, 5 * 2 ** i))
    raise NetworkError(f"Gaia DR4 query failed ({why})")

def columns(t, **kw): return [r["column_name"] for r in tap(f"SELECT column_name FROM tap_schema.columns WHERE table_name='gaiadr4.{t}'", **kw)]

def rows(t, ids, want, chunk=400, **kw):
    """{source_id: [row]} with the wanted columns that the table has."""
    if t not in _COLS: _COLS[t] = columns(t, **kw)
    have = _COLS[t]; cols = ["source_id"] + [w for w in want if w in have]; out = {}
    for i in range(0, len(ids), chunk):
        for r in tap(f"SELECT {','.join(cols)} FROM gaiadr4.{t} WHERE source_id IN ({','.join(map(str, ids[i:i + chunk]))})", **kw): out.setdefault(int(r["source_id"]), []).append(r)
    return out

def to_dr4(dr3, chunk=400):
    """{DR3 number: DR4 number}: the closest neighbour within 1 arcsec and 0.5 mag; stars without one are left out."""
    best = {}
    for i in range(0, len(dr3), chunk):
        for r in tap(f"SELECT dr3_source_id, source_id, angular_distance, magnitude_difference FROM gaiadr4.dr3_neighbourhood WHERE dr3_source_id IN ({','.join(map(str, dr3[i:i + chunk]))})"):
            a, d, m = int(r["dr3_source_id"]), float(r["angular_distance"] or 9e9), abs(float(r["magnitude_difference"] or 0))      # distance in mas
            if d < 1000 and m < 0.5 and (a not in best or d < best[a][1]): best[a] = (int(r["source_id"]), d)
    return {k: v[0] for k, v in best.items()}

TABLES = dict(
    gaia_source=("ruwe", "phot_g_mean_mag", "parallax", "parallax_error", "non_single_star", "radial_velocity", "radial_velocity_error", "rv_amplitude_robust", "phot_variable_flag"),
    ap_xp=("radius_flame", "radius_flame_lower", "radius_flame_upper", "radius_gspphot", "teff_gspphot", "mass_flame", "logg_gspphot"),
    ap_rvs=("radius_flame_spec", "radius_flame_spec_lower", "radius_flame_spec_upper", "teff_gspspec", "mass_flame_spec"),
    all_source_rvs=("rv_chisq_pvalue", "rv_amplitude_robust", "rv_renormalised_gof", "rv_nb_transits", "rv_expected_sig_to_noise", "rv_template_teff", "rv_std_dev_robust", "rv_median_error"),
    nss_two_body_orbit=("solution_type", "period", "eccentricity", "semi_amplitude_primary", "significance"),
    nss_acceleration_astro=("solution_type", "significance"), nss_non_linear_spectro=("solution_type", "significance"),
    nss_multiple_orbits=("solution_type",), nss_resolved_pair=("solution_type",),
    vari_eclipsing_binary=("frequency", "global_ranking", "model_type"), vari_planetary_transit=("transit_period", "transit_depth", "transit_duration"),
    gaia_exoplanet_candidates=("origin", "solution_type", "known_system", "comments"))

def look(dr3, log=print):
    m = to_dr4(dr3); ids = sorted(set(m.values())); log(len(m), "of", len(dr3), "stars have a DR4 number"); out = {a: dict(dr4=b) for a, b in m.items()}
    for t, want in TABLES.items():
        got = rows(t, ids, want); log(t, len(got))
        for a, b in m.items(): out[a][t] = [{k: v for k, v in r.items() if k != "source_id" and v not in ("", "null")} for r in got.get(b, [])]
    return out

BINARY = ("nss_two_body_orbit", "nss_acceleration_astro", "nss_non_linear_spectro", "nss_multiple_orbits", "vari_eclipsing_binary")

def companion_mass(P, K, ecc=0.0, m1=1.0):
    """Minimum companion mass in solar masses from the velocity swing K (km/s), period P (d) and star mass m1: edge-on orbit."""
    fm = 1.0361e-7 * P * K ** 3 * (1 - ecc ** 2) ** 1.5; m = 0.01
    for _ in range(200): m = (fm * (m1 + m) ** 2) ** (1 / 3)
    return m

STAR = 0.10      # solar masses. Hydrogen burning starts near 0.075; the margin keeps brown dwarfs, which are real companions worth reporting

_CACHE = None
def _cache():
    """DR4 is a fixed data release: an answer never changes, so answers are kept (gate trials share one file in the archive file
    cache, production keeps its own). Only answers are stored, never a failure."""
    global _CACHE
    if _CACHE is None:
        import os, sqlite3, threading
        from .config import STATE
        d = os.environ.get("VIC_FILE_CACHE"); p = (os.path.join(d, "gaia_dr4.sqlite") if d else str(STATE / "gaia_dr4_cache.sqlite"))
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            c = sqlite3.connect(p, timeout=60, check_same_thread=False, isolation_level=None); c.execute("PRAGMA journal_mode=WAL")
            c.execute("CREATE TABLE IF NOT EXISTS target(key TEXT PRIMARY KEY, answer TEXT, utc TEXT)")
            c.execute("CREATE TABLE IF NOT EXISTS query(key TEXT PRIMARY KEY, answer TEXT, utc TEXT)"); _CACHE = (c, threading.Lock())
        except (OSError, sqlite3.Error) as e:      # the cache never stops a review: without it every lookup goes to Gaia
            print("Gaia DR4 cache unavailable:", e, flush=True); _CACHE = False
    return _CACHE

def target(ra, dec, tmag, **kw):
    """DR4 record of the star at this position: the source within 10 arcsec whose G is closest to Tmag + 0.4. None if there is none.
    Raises NetworkError when Gaia does not answer: the caller must postpone, not assume. Answers come from the cache when known."""
    key = json.dumps([round(float(ra), 7), round(float(dec), 7), None if tmag is None else round(float(tmag), 4)])
    if not _cache(): return _target(ra, dec, tmag, **kw)
    c, lock = _cache()
    with lock: hit = c.execute("SELECT answer FROM target WHERE key=?", (key,)).fetchone()
    if hit: return json.loads(hit[0])
    out = _target(ra, dec, tmag, **kw)
    with lock: c.execute("INSERT OR REPLACE INTO target VALUES(?,?,?)", (key, json.dumps(out), time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    return out

def _target(ra, dec, tmag, **kw):
    g = [r for r in tap(f"SELECT source_id, phot_g_mean_mag FROM gaiadr4.gaia_source WHERE 1=CONTAINS(POINT(ra,dec),CIRCLE({ra},{dec},{10 / 3600}))", **kw) if r["phot_g_mean_mag"]]
    if not g: return None
    i = int(min(g, key=lambda r: abs(float(r["phot_g_mean_mag"]) - (tmag or 12) - 0.4))["source_id"]); out = dict(dr4=i)
    for t, want in TABLES.items(): out[t] = [{k: v for k, v in r.items() if k != "source_id" and v not in ("", "null")} for r in rows(t, [i], want, **kw).get(i, [])]
    return out

def radius(d):
    """(Rsun, Teff or None, source name) from DR4: FLAME, else GSP-Phot; None if neither."""
    a = (d["ap_xp"] or [{}])[0]
    for k, n in (("radius_flame", "Gaia DR4 FLAME"), ("radius_gspphot", "Gaia DR4 GSP-Phot")):
        if a.get(k) and float(a[k]) > 0.08: return float(a[k]), float(a["teff_gspphot"]) if a.get("teff_gspphot") else None, f"{n} (source_id {d['dr4']})"
    return None

_COLS = {}
def verdict(d, P):
    """'star at P' / 'star at 2P': a DR4 velocity orbit with our period or double it (0.5%) whose companion weighs at least STAR, so the
    dips are eclipses. 'orbit at P' / 'orbit at 2P': the same without a velocity, or with a lighter companion (planet or brown dwarf).
    Else the names of the binary tables that list the star, or None."""
    f = lambda o, k, v=0.0: float(o[k]) if o.get(k) not in (None, "", "null") else v; best = None
    m1 = f((d["ap_xp"] or [{}])[0], "mass_flame", 1.0)
    for o in d["nss_two_body_orbit"]:
        for k, name in ((1, "P"), (2, "2P")):
            if abs(f(o, "period") / (k * P) - 1) < 0.005:
                K = f(o, "semi_amplitude_primary")
                if K > 0 and companion_mass(f(o, "period"), K, min(f(o, "eccentricity"), 0.95), m1) >= STAR: return f"star at {name}"
                best = best or f"orbit at {name}"
    return best or ",".join(t for t in BINARY if d[t]) or None

def shadow(c=None, log=print, status=("SHORTLIST", "STRONG", "OUTBOX", "CAUTION", "CHECK_PRIOR", "UPDATE")):
    from .scores import put
    c = c or connect(); S = []
    for sid, tic, P, fit in c.execute(f"SELECT r.signal_id, r.tic, g.period, r.fit FROM reviews r JOIN signals g ON g.id=r.signal_id WHERE r.status IN ({','.join('?' * len(status))}) AND r.signal_id NOT IN (SELECT signal_id FROM scores WHERE model='gaia-dr4')", status).fetchall():
        g = (json.loads(fit) if fit else {}).get("gaia_source")
        if g: S.append((sid, tic, P, int(g)))
    if not S: return 0
    d = look(sorted({x[3] for x in S}), log)
    for sid, tic, P, g in S:
        if g not in d: continue
        put(c, sid, tic, "gaia-dr4", None, verdict(d[g], P), d[g])
    return len(S)

if __name__ == "__main__":
    print(shadow(connect(sys.argv[1]) if len(sys.argv) > 1 else None), "signals looked up")
