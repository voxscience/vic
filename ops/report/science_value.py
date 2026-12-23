"""Scientific value of each GOLD and provisional GOLD planet (reporting only; writes state/science_value.json and .md).

What makes a candidate worth telescope time, measured the way follow-up teams triage:
- RV mass: predicted semi-amplitude K (Chen & Kipping 2017 mass from radius), host brightness Tmag (PRV needs about Tmag < 10.5).
- Atmospheres: Transmission and Emission Spectroscopy Metrics, TSM and ESM (Kempton et al. 2018, PASP 130, 114401), with their
  JWST follow-up thresholds (TSM > 90 for 1.5-10 Re, > 10 for < 1.5 Re; ESM > 7.5 for rocky planets).
- Under-sampled regimes: radius valley (1.5-2.0 Re), hot-Neptune desert (2-10 Re at P < 4 d, rough box), long period (P > 25 d),
  temperate (insolation 0.25-4 S_earth), additional planet in a known TOI system.
- Host health: Gaia DR3 RUWE (< 1.2 clean single-star fit), TIC contamination.
Tier: "OMG" if at least one high-leverage regime AND a host good enough to use it (Tmag < 10.5 and RUWE < 1.2, or TSM/ESM above
threshold); "high" if one high-leverage regime or a strong metric; "standard" otherwise. Every input is printed with its source."""
import sys; sys.path.insert(0, "/opt/vic/current")
import json, glob, pathlib, sqlite3, numpy as np

DATA = pathlib.Path("/var/lib/vic")
RSUN_AU = 0.00465047; RE_RSUN = 0.009168; MJ_ME = 317.83

def mass_ck(rp):                              # Earth masses from Earth radii, Chen & Kipping (2017) as used by Kempton et al. (2018)
    return 0.9718 * rp ** 3.58 if rp < 1.23 else 1.436 * rp ** 1.70

def tsm_scale(rp):
    return 0.190 if rp < 1.5 else 1.26 if rp < 2.75 else 1.28 if rp < 4.0 else 1.15

def planck(lam_m, T):
    h, c, k = 6.626e-34, 2.998e8, 1.381e-23
    return 1.0 / (lam_m ** 5 * (np.exp(h * c / (lam_m * k * T)) - 1))

def tic_rows(tics):
    from astroquery.mast import Catalogs
    t = Catalogs.query_criteria(catalog="Tic", ID=list(tics)).to_pandas()
    return {int(r["ID"]): r for _, r in t.iterrows()}

def main():
    dos = json.load(open(sorted(glob.glob(str(DATA / "outbox/GOLD_DOSSIER_*")))[-1] + "/gold_dossier.json"))
    planets = dos["planets"]; tic = tic_rows({p["tic"] for p in planets})
    db = sqlite3.connect(f"file:{DATA}/state/vic.db?mode=ro", uri=True)
    known_tois = {}
    from vic.known import load as load_known
    try:
        for t, ks in load_known().items(): known_tois[int(t)] = [k.get("toi") for k in ks]
    except Exception: pass
    out = []
    for p in planets:
        t = p["tic"]; r = tic.get(t); f = p.get("fit") or {}
        P = p["period"]; rp = p["rp"]
        rs = float(r["rad"]) if r is not None and r["rad"] == r["rad"] else None
        ms = float(r["mass"]) if r is not None and r["mass"] == r["mass"] else None
        teff = float(r["Teff"]) if r is not None and r["Teff"] == r["Teff"] else None
        tmag = float(r["Tmag"]); jmag = float(r["Jmag"]) if r["Jmag"] == r["Jmag"] else None; kmag = float(r["Kmag"]) if r["Kmag"] == r["Kmag"] else None
        ruwe = (db.execute("select ruwe from star_props where tic=?", (t,)).fetchone() or (None,))[0]
        contam = float(r["contratio"]) if r["contratio"] == r["contratio"] else None
        mp = mass_ck(rp)
        a_au = ((ms or 1.0) * (P / 365.25) ** 2) ** (1 / 3)
        teq = teff * np.sqrt((rs or 1.0) * RSUN_AU / a_au) * 0.25 ** 0.25 if teff else None
        S = ((rs or 1.0) ** 2 * (teff / 5772) ** 4 / a_au ** 2) if teff else None
        K = 28.4329 * (mp / MJ_ME) * ((ms or 1.0) + mp * 3.003e-6) ** (-2 / 3) * (P / 365.25) ** (-1 / 3)
        tsm = tsm_scale(rp) * rp ** 3 * teq / (mp * rs ** 2) * 10 ** (-jmag / 5) if (teq and rs and jmag is not None) else None
        esm = (4.29e6 * planck(7.5e-6, 1.10 * teq) / planck(7.5e-6, teff) * (rp * RE_RSUN / rs) ** 2 * 10 ** (-kmag / 5)
               if (teq and rs and kmag is not None) else None)
        tsm_thr = 10 if rp < 1.5 else 90 if rp < 10 else 90
        regimes = []
        if 1.5 <= rp <= 2.0: regimes.append("radius valley (1.5-2.0 Re)")
        if P < 4 and 2 <= rp <= 10: regimes.append("hot-Neptune desert")
        if P > 25: regimes.append(f"long period ({P:.1f} d)")
        if S is not None and 0.25 <= S <= 4: regimes.append(f"temperate (S = {S:.2f} S_earth)")
        if known_tois.get(t): regimes.append(f"additional planet in a known TOI system ({', '.join(str(x) for x in known_tois[t][:3])})")
        # near mean-motion resonance with another planet or candidate on the star (TTV potential): known TOIs and Vic signals
        others = []
        try:
            for k_ in load_known().get(t, []):
                try: others.append((f"TOI {k_.get('toi')}", float(k_["period"])))
                except (TypeError, ValueError): pass
        except Exception: pass
        for sid_, per_ in db.execute("select s.id, s.period from signals s join reviews r on r.signal_id=s.id where s.tic=? and r.status in "
                                     "('STRONG','OUTBOX','SHORTLIST','UPDATE','CHECK_PRIOR')", (t,)).fetchall():
            if abs(per_ / P - 1) > 0.01 and all(abs(per_ / q - 1) > 0.01 for _, q in others): others.append((f"Vic signal {sid_}", per_))
        for name, q in others:
            ratio = max(P, q) / min(P, q)
            for a_, b_ in ((2, 1), (3, 2), (4, 3), (5, 3), (5, 4), (3, 1)):
                if abs(ratio / (a_ / b_) - 1) < 0.03:
                    regimes.append(f"near {a_}:{b_} resonance with {name} at {q:.2f} d (ratio {ratio:.3f}): TTVs possible")
        strong = []
        if tsm is not None and tsm > tsm_thr: strong.append(f"TSM {tsm:.0f} > {tsm_thr}")
        if esm is not None and rp < 1.5 and esm > 7.5: strong.append(f"ESM {esm:.1f} > 7.5")
        prv = tmag < 10.5 and (ruwe is not None and ruwe < 1.2)
        if prv: strong.append(f"bright, clean host for RV (Tmag {tmag:.2f}, RUWE {ruwe:.2f}, K about {K:.1f} m/s)")
        tier = "OMG" if regimes and strong else "high" if (regimes or strong) else "standard"
        out.append(dict(tic=t, provisional=bool(p.get("provisional")), period_d=P, rp_re=rp, tier=tier, regimes=regimes, strengths=strong,
                        tmag=tmag, jmag=jmag, kmag=kmag, teff=teff, rstar=rs, mstar=ms, ruwe=ruwe, contamination=contam,
                        mass_pred_me=round(mp, 1), K_pred_ms=round(K, 2), teq_k=teq and round(teq), insolation=S and round(S, 1),
                        tsm=tsm and round(tsm, 1), esm=esm and round(esm, 2),
                        sources="TIC v8.2 (MAST) for Tmag/J/K/Teff/R*/M*/contamination; Gaia DR3 RUWE; mass from Chen & Kipping 2017; TSM/ESM Kempton et al. 2018"))
    order = {"OMG": 0, "high": 1, "standard": 2}; out.sort(key=lambda x: (order[x["tier"]], -(x["tsm"] or 0)))
    json.dump(out, open(DATA / "state/science_value.json", "w"), indent=1, default=float)
    md = ["| TIC | GOLD? | P (d) | Rp (Re) | Tmag | RUWE | K (m/s) | Teq (K) | TSM | ESM | Tier | Why |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in out:
        md.append(f"| {x['tic']} | {'prov.' if x['provisional'] else 'GOLD'} | {x['period_d']:.2f} | {x['rp_re']:.2f} | {x['tmag']:.2f} | "
                  f"{x['ruwe'] if x['ruwe'] is None else round(x['ruwe'], 2)} | {x['K_pred_ms']} | {x['teq_k']} | {x['tsm']} | {x['esm']} | {x['tier']} | "
                  f"{'; '.join(x['regimes'] + x['strengths']) or '-'} |")
    (DATA / "state/science_value.md").write_text("\n".join(md) + "\n"); print("\n".join(md))

if __name__ == "__main__":
    main()
