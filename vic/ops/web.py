"""Vic dashboard on http://localhost:8787, operator status page on /status. Read only: no controls.
/api/status and /api/dashboard are JSON, /plot/<tic>.png is a GOLD planet's folded transit, /healthz answers 200 while the supervisor is alive."""
import calendar, html, json, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ..config import CODE, STATE
from ..db import connect
from . import dashboard, gates, store
from .platform import OPS

def _json(p):
    try: return json.loads((STATE / p).read_text())
    except (OSError, ValueError): return None

def status(c):
    t = time.time(); q = lambda s, *a: c.execute(s, a).fetchall(); jobs = []
    for kind in OPS["heartbeat"]:
        r = q("SELECT state, started, ended, heartbeat, progress, exit_code, note FROM jobs WHERE kind=? ORDER BY id DESC LIMIT 1", kind)
        if not r: jobs.append(dict(kind=kind, state="never run")); continue
        s, st, en, hb, pr, ex, note = r[0]
        jobs.append(dict(kind=kind, state="running" if s == "leased" else s, since_s=round(t - (en or st or t)), heartbeat_s=round(t - hb) if hb and s == "leased" else None,
                         progress=pr, exit_code=ex, note=note, paused=bool(store.get(c, f"pause:{kind}"))))
    health = [dict(zip(("probe", "ok", "value", "detail", "utc"), r)) for r in
              q("SELECT probe, ok, value, detail, utc FROM health WHERE id IN (SELECT MAX(id) FROM health GROUP BY probe) ORDER BY probe")]
    hours = q("SELECT substr(utc,1,13) h, COUNT(*) FROM results WHERE utc > strftime('%Y-%m-%dT%H:%M:%SZ','now','-24 hours') GROUP BY h ORDER BY h")
    alive = max((calendar.timegm(time.strptime(h["utc"], "%Y-%m-%dT%H:%M:%SZ")) for h in health), default=0)
    names = ("utc", "probe", "severity", "action", "result")
    inc = [dict(zip(names, r)) for r in q(f"SELECT {','.join(names)} FROM incidents ORDER BY id DESC LIMIT 40")]
    v = _json("truth/vetted.json") or {}; e = _json("evidence/scorecards.json") or {}; tiers = {}
    for x in e.get("cards", []): tiers[x["tier"]] = tiers.get(x["tier"], 0) + 1
    tr = dict(q("SELECT method, COUNT(*) FROM truth_copies GROUP BY 1")); T = OPS["truth_campaign"]
    return dict(utc=store.now(), release=CODE.name[:12], supervisor_seen_s=round(t - alive) if alive else None, jobs=jobs, health=health,
                breakers={n: gates.breaker(c, n)["state"] for n in ("mast", "exofop", "gaia")},
                throughput=dict(last_hour=q("SELECT COUNT(*) FROM results WHERE utc > strftime('%Y-%m-%dT%H:%M:%SZ','now','-1 hour')")[0][0], by_hour=hours),
                targets=dict(q("SELECT status, COUNT(*) FROM targets GROUP BY 1")), reviews=dict(q("SELECT status, COUNT(*) FROM reviews GROUP BY 1")),
                tiers=dict(VETTED_known=v.get("known"), VETTED_new=v.get("new"), **tiers), tiers_utc=dict(vetted=v.get("utc"), evidence=e.get("utc")),
                truth=dict(injections=tr.get("inject", 0), injections_target=T["injections"], scrambles=tr.get("scramble", 0), scrambles_target=T["scrambles"]),
                incidents=inc)

def overall(s):
    if s["supervisor_seen_s"] is None or s["supervisor_seen_s"] > 300: return "bad", "Supervisor not reporting"
    hunt = next(j for j in s["jobs"] if j["kind"] == "hunt"); bad = [h["probe"] for h in s["health"] if h["ok"] == 0]
    if hunt["state"] != "running" and OPS["workers"]["hunt"]: return "bad", "Hunt not running"
    if bad: return "warn", "Needs attention: " + ", ".join(bad)
    return "good", "All checks pass"

def ago(s):
    if s is None: return ""
    return f"{s:.0f} s" if s < 120 else f"{s / 60:.0f} min" if s < 7200 else f"{s / 3600:.0f} h" if s < 172800 else f"{s / 86400:.0f} d"

CSS = """:root{color-scheme:light dark;--bg:#f6f7f9;--card:#fff;--ink:#1b2330;--dim:#5d6878;--line:#dfe3e9;--good:#1c7c4a;--warn:#a15c00;--bad:#b3261e;--bar:#3f6fb5}
@media(prefers-color-scheme:dark){:root{--bg:#12161d;--card:#1a2029;--ink:#e6eaf0;--dim:#96a1b1;--line:#2c3542;--good:#5fc48e;--warn:#e0a44a;--bad:#f08a80;--bar:#6f9bdc}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,Segoe UI,sans-serif}main{max-width:1080px;margin:0 auto;padding:24px 16px}
h1{font-size:22px;margin:0}h2{font-size:15px;margin:28px 0 8px}.state{font-weight:600}.good{color:var(--good)}.warn{color:var(--warn)}.bad{color:var(--bad)}.dim{color:var(--dim)}
.wrap{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:6px}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:7px 12px;border-top:1px solid var(--line);vertical-align:top}
tr:first-child th{border-top:0;color:var(--dim);font-weight:500;font-size:13px}td{font-variant-numeric:tabular-nums}.bars{display:flex;align-items:flex-end;gap:3px;height:80px;padding:12px}.bars i{flex:1;background:var(--bar);min-height:1px}"""

def e(x): return html.escape("" if x is None else str(x))
def table(head, rows):
    return "<div class=wrap><table><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + \
           "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows) + "</table></div>"
def mark(ok): return '<span class=dim>unknown</span>' if ok is None else '<span class=good>ok</span>' if ok else '<span class=bad>fail</span>'

def page(s):
    cls, txt = overall(s); tr = s["truth"]; top = max((n for _, n in s["throughput"]["by_hour"]), default=1)
    bars = "".join(f'<i style="height:{100 * n / top:.0f}%" title="{e(h)}h UTC: {n} stars"></i>' for h, n in s["throughput"]["by_hour"])
    workers = table(("Worker", "State", "For", "Last progress", "Detail"), [(e(j["kind"]), "paused" if j.get("paused") else e(j["state"]), ago(j.get("since_s")),
                    ago(j.get("heartbeat_s")), e(j.get("progress") or j.get("note"))) for j in s["jobs"]])
    checks = table(("Check", "Result", "Value", "Detail", "Measured (UTC)"), [(e(h["probe"]), mark(h["ok"]), e(h["value"]), e(h["detail"]), e(h["utc"])) for h in s["health"]])
    tiers = table(("Tier", "Signals"), [(e(k.replace("_", ", ")), "not computed yet" if v is None else v) for k, v in s["tiers"].items()])
    reviews = table(("Review result", "Signals"), [(e(k), v) for k, v in s["reviews"].items()])
    truth = table(("Test copies", "Done", "Target"), [("Injected planets", f"{tr['injections']:,}", f"{tr['injections_target']:,}"), ("Scrambled", f"{tr['scrambles']:,}", f"{tr['scrambles_target']:,}")])
    queue = table(("Stars", "Count"), [(e(k), f"{v:,}") for k, v in s["targets"].items()])
    level = dict(critical="bad", warning="warn")
    inc = table(("Time (UTC)", "Area", "Level", "Action", "Result"), [(e(i["utc"]), e(i["probe"]), f'<span class={level.get(i["severity"], "dim")}>{e(i["severity"])}</span>',
                e(i["action"]), e(i["result"])) for i in s["incidents"]])
    return f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width"><meta http-equiv=refresh content=30><title>Vic status</title><style>{CSS}</style><main>
<h1>Vic: operator status</h1><p><a href="/">Dashboard</a></p><p><span class="state {cls}">{e(txt)}</span> <span class=dim>release {e(s['release'])}, {e(s['utc'])}</span></p><h2>Workers</h2>{workers}<h2>Health checks</h2>{checks}
<h2>Throughput: {s['throughput']['last_hour']:,} stars in the last hour (bars: last 24 h)</h2><div class="wrap bars">{bars}</div><h2>Tiers</h2>{tiers}<h2>Reviews</h2>{reviews}
<h2>Truth campaign</h2>{truth}<h2>Targets</h2>{queue}<h2>Incidents</h2>{inc}</main></html>"""

class Handler(BaseHTTPRequestHandler):
    timeout = 30
    def do_GET(self):
        c = None; ct, code = "text/plain", 200
        try:
            c = connect(); s = status(c); path = self.path.split("?")[0]
            if path == "/healthz":
                ok = s["supervisor_seen_s"] is not None and s["supervisor_seen_s"] < 300
                body, code = (b"ok\n", 200) if ok else (b"supervisor not reporting\n", 503)
            elif path == "/api/status": body, ct = json.dumps(s, default=str).encode(), "application/json"
            elif path == "/status": body, ct = page(s).encode(), "text/html; charset=utf-8"
            elif path == "/": body, ct = dashboard.PAGE.encode(), "text/html; charset=utf-8"
            elif path == "/api/dashboard": body, ct = json.dumps(dashboard.data(c, s), default=str).encode(), "application/json"
            elif path.startswith("/plot/") and path.endswith(".png") and path[6:-4].isdigit():
                f = dashboard.plot_path(c, int(path[6:-4]))
                if f: body, ct = f.read_bytes(), "image/png"
                else: body, code = b"not found\n", 404
            else: body, code = b"not found\n", 404
        except Exception as ex: body, ct, code = f"status unavailable: {type(ex).__name__}\n".encode(), "text/plain", 500
        finally:
            if c is not None: c.close()
        self.send_response(code)
        for k, v in (("Content-Type", ct), ("Content-Length", str(len(body))), ("Cache-Control", "no-store")): self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass

def main():
    from .stop import Stopper
    stop = Stopper(); heart = store.Heart(); W = OPS["web"]
    srv = ThreadingHTTPServer((W["host"], W["port"]), Handler); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); print("status page on port", W["port"], flush=True)
    while not stop.is_set():
        try:                                                 # progress = the page really answers
            with urllib.request.urlopen(f"http://127.0.0.1:{W['port']}/api/status", timeout=20) as r: r.read()
            heart.beat("serving", force=True)
        except Exception as ex: print("self check failed:", repr(ex), flush=True)
        stop.wait(20)

if __name__ == "__main__":
    from .stop import run_worker
    run_worker(main)
