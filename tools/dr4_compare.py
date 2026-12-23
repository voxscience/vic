"""What the Gaia DR4 switches (decisions 0028, 0029) would change for every scorecard. Reads only; needs the DR4 rows in the table scores.

  python tools/dr4_compare.py <database with scores> <scorecards.json>"""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import collections, json, sqlite3, sys
from vic import gaia_dr4 as G
from vic.analyze import stellar

def main():
    c = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True); cards = json.load(open(sys.argv[2]))["cards"]; n = collections.Counter(); out = []
    for x in cards:
        q = c.execute("SELECT detail FROM scores WHERE signal_id=? AND model='gaia-dr4'", (x["signal_id"],)).fetchone()
        if not q: n[x["tier"], "not looked up"] += 1; continue
        f = json.loads(c.execute("SELECT fit FROM reviews WHERE signal_id=?", (x["signal_id"],)).fetchone()[0]); d = json.loads(q[0]); r = G.radius(d); v = G.verdict(d, f["period"]) or ""; why = []
        if v.startswith("star at"): why.append("rejected: " + v)
        rp = f["rp_re"]
        if r:
            rp = f["rp_re"] * r[0] / f["rstar"]; old = stellar({}, dict(rad=f["rstar"], teff=f.get("teff")))[1]; new = stellar({}, dict(rad=r[0], teff=r[1]))[1]
            m = (f.get("rho_max_ratio") or 9) * old / new
            if m < 1 / 6: why.append(f"rejected: transit too long for the star ({m:.2f})")
            if rp > 22: why.append("rejected: too large")
        known = r is not None or not str(f.get("rstar_source", "assumed" if f["rstar"] == 1.0 else "TIC")).startswith("assumed"); s4 = "gold" if known and rp <= 8 else "silver" if rp <= 22 else "FAIL"
        R = {**x["results"], "S4": s4}; tier = "BRONZE" if why else "GOLD" if set(R.values()) == {"gold"} else "SILVER" if set(R.values()) <= {"gold", "silver"} else "BRONZE"
        n[x["tier"], tier] += 1
        if tier != x["tier"] or why or abs(rp / f["rp_re"] - 1) > 0.1 or x["tier"] == "GOLD": out.append((x["tier"], "->", tier, x["tic"], x["signal_id"], f"P {x['period']}", f"Rp {f['rp_re']:.2f} -> {rp:.2f}", x["results"]["S4"], s4, why or ""))
    for k, v in sorted(n.items()): print(k, v)
    for o in out: print(*o)

if __name__ == "__main__":
    main()
