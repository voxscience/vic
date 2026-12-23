"""What each vetting flag costs: how many injected planets it rejects against how many scrambled and inverted false alarms.
Same table for the LEO-Vetter tests (shadow). Input: campaign TCEs above the CANDIDATE SNR/SDE. Writes
state/truth/flag_cost.json and FLAG_COST.md. Changes nothing."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import collections, json, time
from vic.config import STATE, CAND_SNR, CAND_SDE
from vic.db import connect
from vic.numbers import PROD
SRC = ("inject", "scramble", "invert")
def table(rows, col):
    """rows: (source, flags). Per flag: TCEs that carry it, and TCEs that carry only it, by source."""
    tot, any_, sole = collections.Counter(), collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for r in rows:
        fl = {x for x in (r[col] or "").split(",") if x}; tot[r[0]] += 1
        for x in fl: any_[x][r[0]] += 1
        if len(fl) == 1: sole[next(iter(fl))][r[0]] += 1
        if fl: any_["(any)"][r[0]] += 1
    return dict(tot), [dict(flag=x, **{f"{s}_any": any_[x][s] for s in SRC}, **{f"{s}_only": sole[x][s] for s in SRC}) for x in sorted(any_, key=lambda x: (-any_[x]["inject"], x))]
def md(title, tot, t):
    n = [tot.get(s, 0) for s in SRC]; pc = lambda k, n: f"{k} ({100 * k / n:.1f}%)" if n else "0"
    return [f"## {title}", "", f"TCEs: {n[0]} injected planets, {n[1]} scrambled, {n[2]} inverted.", "",
            "| flag | planets rejected | by this flag alone | scrambles rejected | alone | inverted rejected | alone |", "|---|---|---|---|---|---|---|",
            *["| " + r["flag"] + " | " + " | ".join(f"{pc(r[s + '_any'], m)} | {r[s + '_only']}" for s, m in zip(SRC, n)) + " |" for r in t], ""]
def main():
    c = connect(); OUT = STATE / "truth"; OUT.mkdir(exist_ok=True)
    rows = c.execute("SELECT t.source, t.flags, l.reasons, l.error IS NULL AND l.tce_id IS NOT NULL FROM tces t LEFT JOIN leo_metrics l ON l.tce_id=t.id "
                     f"WHERE t.snr>=? AND t.sde>=? AND t.{PROD} AND (t.source IN ('scramble','invert') OR (t.source='inject' AND t.is_injection=1))",
                     (CAND_SNR, CAND_SDE)).fetchall()
    v, l = table(rows, 1), table([r for r in rows if r[3]], 2); utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (OUT / "flag_cost.json").write_text(json.dumps(dict(utc=utc, vic=v, leo=l), indent=1))
    m = [f"# Flag cost, {utc}", "", f"Campaign TCEs with SNR >= {CAND_SNR} and SDE >= {CAND_SDE}.", "", *md("Vic flags (live)", *v), *md("LEO-Vetter tests (shadow, not used)", *l)]
    (OUT / "FLAG_COST.md").write_text("\n".join(m) + "\n", encoding="utf-8"); print("\n".join(m))
if __name__ == "__main__": main()
