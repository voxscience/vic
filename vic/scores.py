"""Outside and own scores for signals (decisions 0025, 0027). SHADOW: stored in the table scores, read by nothing that decides.

ExoMiner++ (Valizadegan et al. 2025, Zenodo 15466292, CC BY 4.0): scores of SPOC 2-minute TCEs, sectors 1-67. A signal gets the score of
the TCE at the same period and transit time on its star; where several sector runs match, the one with the highest MES. Objects of
its training set are marked, because their score says nothing new. Own model: tools/own_model.py."""
import csv, json, pathlib, sys, numpy as np
from .config import STATE
from .db import connect, now
EXT = STATE / "ext"

def exominer(folder=EXT):
    """{tic: [dict(P, t0, dur_d, score, mes, run, label)]}"""
    out = {}
    for f in sorted(pathlib.Path(folder).glob("exominerplusplus_catalog_*.csv")):
        trained = "labeled" in f.name
        with open(f, encoding="utf-8", errors="replace") as fh:
            for r in csv.DictReader(l for l in fh if not l.startswith("#")):
                try:
                    x = (dict(P=float(r["tce_period"]), t0=float(r["tce_time0bk"]), dur_d=float(r["tce_duration"]), score=float(r["score"]), mes=float(r["tce_max_mult_ev"]), run=r["uid"], label=r["label"]) if trained else
                         dict(P=float(r["Orbital Period [day]"]), t0=float(r["Transit Epoch [BTJD]"]), dur_d=float(r["Transit Duration [hour]"]) / 24, score=float(r["ExoMiner Score"]), mes=float(r["MES"]), run=r["TCE ID"], label=None))
                    out.setdefault(int(r["target_id"] if trained else r["TIC ID"]), []).append(x)
                except (ValueError, KeyError): continue
    return out

def match(rows, P, t0, dur_d):
    """Best catalogue TCE at the same period (0.3%) whose nearest transit is at most one duration from ours; t0 in BTJD."""
    good = []
    for x in rows:
        if abs(x["P"] / P - 1) > 0.003: continue
        n = round((x["t0"] - t0) / P); off = abs(x["t0"] - t0 - n * P)
        if off <= max(dur_d, x["dur_d"], 0.04): good.append(dict(x, off_h=round(off * 24, 2)))
    return max(good, key=lambda x: x["mes"]) if good else None

def put(c, sid, tic, model, score, label=None, detail=None):
    c.execute("INSERT OR REPLACE INTO scores(signal_id, tic, model, score, label, detail, utc) VALUES(?,?,?,?,?,?,?)", (sid, tic, model, score, label, json.dumps(detail) if detail else None, now()))

def shadow(c=None, log=print):
    """Look up every CANDIDATE and KNOWN signal. Cheap: the catalogue is local."""
    c = c or connect(); cat = exominer()
    if not cat: log("ExoMiner++ tables not present in", EXT); return 0
    n = 0
    for sid, tic, P, t0, dur in c.execute("SELECT id, tic, period, t0, dur_h FROM signals WHERE verdict IN ('CANDIDATE', 'KNOWN', 'LONG') AND period > 0").fetchall():
        m = match(cat.get(tic, []), P, t0 - 2457000, dur / 24)
        if m: put(c, sid, tic, "exominer++", m["score"], "training set: " + m["label"] if m["label"] else None, dict(run=m["run"], mes=m["mes"], off_h=m["off_h"])); n += 1
    return n

if __name__ == "__main__":
    print(shadow(), "signals matched")
