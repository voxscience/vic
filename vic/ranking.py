"""Expected new planets per star (decision 0036): the order in which stars are searched.

  score = sqrt(physics) x sectors x host factor
  physics = sum over planet sizes and periods of  occurrence x transit probability x measured recovery
Recovery is the share of the truth campaign's injected planets that became CANDIDATEs, by number of transits and expected SNR; the
noise is the measured CDPP of searched stars by TESS magnitude. Both are in ranking.json, made by tools/ranking_fit.py. The occurrence
rates are rounded literature values. The form (square root, sector count, host factor) was chosen on our own finds, see the record."""
import json, pathlib
import numpy as np

T = json.loads((pathlib.Path(__file__).parent / "ranking.json").read_text())
SNR, NT, TM = (np.array(T[k], float) for k in ("snr_edges", "transit_edges", "tmag_edges"))
RP, PD = np.array([1.2, 1.7, 2.4, 3.4, 5.5, 11.0]), np.array([0.8, 1.8, 5.0, 14.0, 30.0])            # Earth radii, days
FGK = np.array([[.004, .02, .08, .10, .08], [.002, .012, .06, .10, .08], [.0005, .005, .05, .11, .09],
                [.0003, .002, .02, .05, .05], [.0002, .001, .005, .012, .015], [.0002, .0025, .004, .003, .004]])
M = FGK * np.array([3.0, 2.5, 1.8, 0.8, 0.4, 0.4])[:, None]
HOST = 3.0        # stars with a TOI: measured 5 (6 finds), kept lower because it rests on so few

def fill(x, v): x = np.asarray(x, float); return np.where(np.isfinite(x), x, v)

def physics(n, tmag, teff, rad, mass, contratio):
    n, tm, teff = np.asarray(n, float), fill(tmag, 18.0), fill(teff, 5500.0); rad = np.clip(fill(rad, 1.0), 0.1, 4)
    mass = np.where(np.isfinite(np.asarray(mass, float)), np.asarray(mass, float), np.clip(rad, 0.1, 1.3)); ct = np.clip(fill(contratio, 0.0), 0, 10)
    rec, mid = np.array(T["recovery"]), (TM[:-1] + TM[1:]) / 2; cool = np.clip((4300 - teff) / 600, 0, 1); tot = np.zeros(len(n))
    noise = [np.exp(np.interp(tm, mid, np.log(q))) for q in np.array(T["noise"]).T]           # 15, 50 and 85% of the stars of a magnitude
    for j, P in enumerate(PD):
        a = (mass * (P / 365.25) ** 2) ** (1 / 3); ptr = np.clip(0.00465 * rad / a, 0, 1); dur = 10.4 * (P / 365.25) ** (1 / 3) * rad / mass ** (1 / 3)
        nt = n * 27 * 0.85 / P; ti = np.clip(np.digitize(nt, NT) - 1, 0, len(NT) - 2)
        for i, rp in enumerate(RP):
            depth = 84 * rp ** 2 / rad ** 2 / (1 + ct); p = 0
            for s, w in zip(noise, (0.3, 0.4, 0.3)):
                p = p + w * rec[ti, np.clip(np.digitize(T["snr_scale"] * depth / s * np.sqrt(nt * dur), SNR) - 1, 0, len(SNR) - 2)]
            tot += (FGK[i, j] * (1 - cool) + M[i, j] * cool) * ptr * p
    return tot

def score(n, tmag, teff, rad, mass, contratio, host):
    """Predicted new leads per star: scaled so that the stars searched before 2026-12-16 reproduce their number of leads."""
    return T["scale"] * np.sqrt(physics(n, tmag, teff, rad, mass, contratio)) * np.asarray(n, float) * np.where(host, HOST, 1.0)

def value(full, at_search, searched, old_rules, gain):
    """What a (new) search of the star is worth. full: score with today's data; at_search: score with the data of its last search."""
    again = np.maximum(full - at_search, 0) + np.where(old_rules, gain * at_search, 0.0)
    return np.where(searched, again, full)
