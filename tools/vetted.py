"""VETTED tier report (decision 0011): signals that pass every automatic test, known and new, with measured completeness
and reliability per SNR bin. Writes state/truth/vetted.json and VETTED.md. Changes no verdicts."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
import json, time
from vic import numbers as N, sample
from vic.config import STATE
from vic.db import connect
c = connect(); OUT = STATE / "truth"; OUT.mkdir(exist_ok=True)
rows = N.vetted(c); C = N.completeness(c); scr, inv = N.escapes(c, "scramble"), N.escapes(c, "invert")
searched = c.execute("SELECT COUNT(*) FROM results").fetchone()[0]; R = N.reliability(rows, scr, searched)
leo = c.execute("SELECT COUNT(*), SUM(l.fa=0 AND l.fp=0) FROM leo_metrics l JOIN tces t ON t.id=l.tce_id WHERE t.source='real' AND l.error IS NULL").fetchone()
known, new = sum(r["cls"] == "known" for r in rows), sum(r["cls"] == "new" for r in rows)
utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
(OUT / "vetted.json").write_text(json.dumps(dict(utc=utc, searched=searched, known=known, new=new, completeness=C, scramble=scr, invert=inv,
                                                 outcomes=N.outcomes(c), reliability=R, leo_real=leo, rows=rows), indent=1))
H = N.headline(c, rows); share = sample.coverage(c)
(OUT / "headline.json").write_text(json.dumps(dict(utc=utc, samples=H, star_values=share), indent=1))
md = [f"# VETTED tier, {utc}", "", *N.headline_md(H), "", f"Samples: vic/sample.py; catalogue values present for {share:.0%} of the searched stars.", "", f"Stars searched: {searched}. VETTED signals: {known + new} ({known} known, {new} new). "
      "Automatic vetting only: not validated planets. GOLD/SILVER are unchanged (decision 0008).", "",
      f"R_FA from {scr['copies']} scrambled copies. '>=' marks bins without escapes, where only the 1-sigma limit is known.", "",
      "| detected SNR | known | new | expected false alarms | R_FA | R_FA 1-sigma low |", "|---|---|---|---|---|---|",
      *[f"| {r['snr']} | {r['known']} | {r['new']} | {N.f(r['expected_false'])} | {'>= ' + N.f(r['R_FA_lo']) if r['expected_false'] == 0 else N.f(r['R_FA'])} | {N.f(r['R_FA_lo'])} |" for r in R if r["known"] or r["new"]],
      "", "## Completeness (truth campaign)", "", *N.completeness_md(C), "", "## Null escapes (truth campaign)", "", *N.escapes_md(scr, inv)]
(OUT / "VETTED.md").write_text("\n".join(md) + "\n", encoding="utf-8"); print("\n".join(md))
