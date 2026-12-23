"""Write state/status.json and status.html (open in any browser)."""
import json, html, time, shutil
from .config import ROOT, STATE, localize

def write(c, rate_per_h):
    q = dict(c.execute("SELECT status, COUNT(*) FROM targets GROUP BY status").fetchall())
    v = dict(c.execute("SELECT verdict, COUNT(*) FROM signals GROUP BY verdict").fetchall())
    free = shutil.disk_usage(str(ROOT)).free / 2**30
    st = dict(utc=time.strftime("%Y-%m-%d %H:%M:%S"), queue=q, verdicts=v, stars_per_hour=round(rate_per_h, 1), disk_free_gib=round(free, 1))
    (STATE / "status.json").write_text(json.dumps(st, indent=1))
    rows = c.execute("""SELECT s.tic, s.kind, s.period, s.dur_h, s.depth_ppm, s.snr, s.rp_re, s.ntr, s.flags, s.verdict, s.plot, t.teff, t.rad, t.tmag, t.known_toi
                        FROM signals s LEFT JOIN targets t USING(tic) WHERE s.verdict IN ('CANDIDATE','SINGLE')
                        ORDER BY (s.verdict='CANDIDATE') DESC, s.snr DESC LIMIT 300""").fetchall()
    tr = []
    for r in rows:
        tic, kind, P, dh, dep, snr, rp, ntr, fl, ver, plot, teff, rad, tmag, ktoi = r
        plot = localize(plot)
        link = f'<a href="file:///{plot}">plot</a>' if plot else ""
        exo = f'<a href="https://exofop.ipac.caltech.edu/tess/target.php?id={tic}">ExoFOP</a>'
        tr.append("<tr>" + "".join(f"<td>{x}</td>" for x in [
            ver, tic, kind, "" if P is None else f"{P:.4f}", f"{dh:.2f}", f"{dep:.0f}", f"{snr:.1f}", f"{rp:.2f}",
            ntr, html.escape(fl or ""), "" if teff is None else f"{teff:.0f}", "" if rad is None else f"{rad:.2f}",
            "" if tmag is None else f"{tmag:.1f}", html.escape(ktoi or ""), link + " " + exo]) + "</tr>")
    short = []
    try:
        for tic, score, fit, pkg, stt in c.execute("select tic, score, fit, package, status from reviews where status in ('STRONG','SHORTLIST','UPDATE','CAUTION') order by (status='STRONG') desc, status desc, score desc"):
            f = json.loads(fit); pkg = localize(pkg)
            short.append(f"<tr><td>{stt}</td><td>{tic}</td><td>{f['period']:.5f}</td><td>{f['depth_ppm']:.0f} &plusmn; {f['depth_err_ppm']:.0f}</td>"
                         f"<td>{f['duration_h']:.2f}</td><td>{f['rp_re']:.2f}</td><td>{f['depth_snr']:.1f}</td>"
                         f"<td><a href=\"file:///{pkg}/REPORT.md\">report</a> <a href=\"file:///{pkg}/transit.png\">plot</a> "
                         f"<a href=\"https://exofop.ipac.caltech.edu/tess/target.php?id={tic}\">ExoFOP</a></td></tr>")
        nrev = dict(c.execute("select status, count(*) from reviews group by status").fetchall())
    except Exception:
        nrev = {}
    short_html = (f"<h3>Shortlist after second-pass review ({html.escape(json.dumps(nrev))})</h3><table><tr><th>status</th><th>TIC</th><th>P (d)</th>"
                  f"<th>depth ppm</th><th>T14 (h)</th><th>Rp (Re)</th><th>sigma</th><th>package</th></tr>{''.join(short)}</table>"
                  f"<h3>All automated candidates</h3>")
    head = "".join(f"<th>{h}</th>" for h in ["verdict", "TIC", "type", "P (d)", "dur (h)", "depth ppm", "SNR", "Rp (Re)", "transits",
                                               "flags", "Teff", "R*", "Tmag", "known TOIs on star", "links"])
    page = f"""<!doctype html><meta charset=utf-8><meta http-equiv=refresh content=300><title>Vic</title>
<style>body{{font-family:system-ui;background:#111;color:#ddd;margin:20px}}table{{border-collapse:collapse;font-size:13px}}
td,th{{border:1px solid #333;padding:3px 6px}}a{{color:#8cf}}</style>
<h2>Vic status - {st['utc']}</h2>
<p>Queue: {html.escape(json.dumps(q))} | Signals: {html.escape(json.dumps(v))} | {st['stars_per_hour']} stars/h | disk free {st['disk_free_gib']} GiB</p>
<p>CANDIDATE = periodic signal that passed every automated check and doesn't match a known TOI. These are leads, not planets:
check the plot, then ExoFOP (is it already a CTOI or a known eclipsing binary?) before claiming anything.</p>
{short_html}<table><tr>{head}</tr>{''.join(tr)}</table>"""
    (ROOT / "status.html").write_text(page, encoding="utf-8")
