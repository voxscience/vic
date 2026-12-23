"""Decision 0043: offline simulation of stopping rules for the iterative search under rule C, on stored truth-campaign TCEs.

With pink_sde_gate on, analyze.py no longer stops the search at SDE < 10, so every star is searched again until the BLS
spectrum SNR falls below its threshold: about twice the BLS passes per star. A stopping rule only removes the ranks at and
after the stop; ranks before it are identical, so re-scoring stored TCEs is exact, with one correction: a CANDIDATE demoted to
WEAK by a later "repeat-of-earlier-signal" is a CANDIDATE again when the repeat is no longer searched.

Read-only.  python tools/rule_c_stop_sim.py [db] [commit-prefix] [--after UTC] [--before UTC]
"""
import sqlite3, sys, math, collections

DB = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "/var/lib/vic/state/vic.db"
COMMIT = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("-") else "4bb4c8a"
AFTER = sys.argv[sys.argv.index("--after") + 1] if "--after" in sys.argv else ""
BEFORE = sys.argv[sys.argv.index("--before") + 1] if "--before" in sys.argv else "9"
PINK_SNR, PINK_SDE, PINK_ALONE, PINK_FILL = 10.5, 8.0, 30.0, 0.15


def strong(t):
    fill = (t["dur_h"] / 24) / t["period"] if t["period"] else 1
    return fill <= PINK_FILL and (((t["snr_pink"] or 0) > PINK_SNR and (t["sde"] or 0) >= PINK_SDE) or (t["snr_pink"] or 0) > PINK_ALONE)


def poisson95(k):
    from scipy.stats import chi2
    return (float(chi2.ppf(.025, 2 * k) / 2) if k else 0.0, float(chi2.ppf(.975, 2 * k + 2) / 2))


def load():
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    runs = "run_id IN (SELECT run_id FROM runs WHERE kind='truth' AND dev=0 AND commit_sha LIKE ?)"
    cols = "id, run_id, tic, source, k, injection_id, rank, period, dur_h, snr, snr_pink, sde, verdict, coalesce(flags,''), utc"
    names = cols.replace("coalesce(flags,'')", "flags").split(", ")
    copies = collections.defaultdict(list)
    q = f"SELECT {cols} FROM tces WHERE {runs} AND source IN ('inject','scramble','invert')" + " AND utc>=? AND utc<?"
    for r in c.execute(q, (COMMIT + "%",) + (AFTER, BEFORE)):
        t = dict(zip(names, r))
        key = (t["run_id"], t["tic"], t["source"], t["k"], t["injection_id"] if t["source"] == "inject" else None)
        copies[key].append(t)
    ncop = dict(c.execute(f"SELECT method, COUNT(*) FROM truth_copies WHERE {runs}" + " AND utc>=? AND utc<?" + " GROUP BY 1",
                          (COMMIT + "%",) + (AFTER, BEFORE)).fetchall())
    inj = {}
    for i, P, snr, outcome, recP in c.execute(f"SELECT id, period, exp_snr, outcome, rec_period FROM injections WHERE dist='leo' AND exp_snr IS NOT NULL AND {runs}"
                                              + " AND utc>=? AND utc<?", (COMMIT + "%",) + (AFTER, BEFORE)):
        inj[i] = (P, snr, outcome, recP)
    return copies, ncop, inj


def simulate(rows, stop):
    """rows of one copy -> (kept CANDIDATE rows, BLS passes, fits). stop(t) -> 'before' (break before the fit), 'after' (fit, then
    break; the row itself is kept if it is a CANDIDATE), or None."""
    rows = sorted(rows, key=lambda t: t["rank"]); kept = []
    for t in rows:
        s = stop(t)
        if s == "before": return finish(kept, rows), len(kept) + 1, len(kept)
        kept.append(t)
        if s == "after": return finish(kept, rows), len(kept) + 1, len(kept)
    return finish(kept, rows), len(kept) + 1, len(kept)          # the search ended on its own: one more BLS pass that found nothing


def finish(kept, rows):
    """CANDIDATE verdicts after the stop: stored CANDIDATEs, plus CANDIDATEs that only a dropped later repeat had demoted."""
    ids = {t["id"] for t in kept}; out = []
    for t in kept:
        if t["verdict"] == "CANDIDATE": out.append(t); continue
        if t["verdict"] == "WEAK" and not t["flags"] and strong(t):
            later = [u for u in rows if u["rank"] > t["rank"] and "repeat-of-earlier-signal" in u["flags"]
                     and min(abs(u["period"] / t["period"] - n) for n in (0.5, 1, 2)) < 0.002]
            if later and not any(u["id"] in ids for u in later): out.append(t)
    return out


def match(t, P):
    return any(abs(t["period"] / (P * m) - 1) < 0.01 for m in (1,))


RULES = {
    "live rule C (no SDE stop)": lambda t: None,
    "stop SDE < 10 (old stop)": lambda t: "before" if (t["sde"] or 0) < 10 else None,
    "stop SDE < 8 (rule C's own SDE)": lambda t: "before" if (t["sde"] or 0) < PINK_SDE else None,
    "stop SDE < 7": lambda t: "before" if (t["sde"] or 0) < 7 else None,
    "stop SDE < 6": lambda t: "before" if (t["sde"] or 0) < 6 else None,
    "stop SDE < 8 after fit unless pink > 30": lambda t: "after" if (t["sde"] or 0) < PINK_SDE and (t["snr_pink"] or 0) <= PINK_ALONE else None,
}


def main():
    copies, ncop, inj = load()
    base_rec = {}
    for key, rows in copies.items():
        if key[2] == "inject" and key[4] in inj:
            P = inj[key[4]][0]; base_rec[key[4]] = any(match(t, P) for t in finish(rows, rows))
    strong_set = [i for i, v in inj.items() if v[1] >= 9]
    print(f"copies {ncop}; injections exp SNR>=9: {len(strong_set)}; stored-CANDIDATE recoveries {sum(base_rec.get(i, False) for i in strong_set)}")
    out = {}
    for name, stop in RULES.items():
        rec, esc, esc_stars, passes, fits, n = set(), 0, set(), 0, 0, 0
        for key, rows in copies.items():
            cand, p, f = simulate(rows, stop); passes += p; fits += f; n += 1
            if key[2] == "inject" and key[4] in inj:
                if any(match(t, inj[key[4]][0]) for t in cand): rec.add(key[4])
            elif key[2] == "scramble" and cand:
                esc += len(cand); esc_stars.add(key[1])
        # copies with no TCE at all: one BLS pass each
        total = sum(ncop.get(m, 0) for m in ("inject", "scramble", "invert")); passes += total - n
        k9 = sum(i in rec for i in strong_set); k30 = sum(i in rec for i in strong_set if inj[i][1] >= 30); n30 = sum(inj[i][1] >= 30 for i in strong_set)
        ns = ncop.get("scramble", 0); lo, hi = poisson95(esc)
        out[name] = dict(sens9=k9 / len(strong_set), k9=k9, strong=k30 / n30 if n30 else None, k30=k30, n30=n30, escapes=esc, stars=len(esc_stars),
                         per_1000=1000 * esc / ns, lo=1000 * lo / ns, hi=1000 * hi / ns, passes_per_copy=passes / total, fits_per_copy=fits / total)
        o = out[name]
        print(f"{name:<42} C9 {o['sens9']:.3f} ({k9}) strong {o['strong']:.3f} ({k30}/{n30}) escapes {esc} on {len(esc_stars)} stars "
              f"{o['per_1000']:.2f}/1000 ({o['lo']:.2f}-{o['hi']:.2f}) BLS passes/copy {o['passes_per_copy']:.2f} fits/copy {o['fits_per_copy']:.2f}")
    return out


if __name__ == "__main__":
    main()
