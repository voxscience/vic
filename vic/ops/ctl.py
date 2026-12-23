"""Operator commands:  vicctl status | pause <worker> | resume <worker> | run <review|deep|refresh|backup|daily|feed> | incidents [n]"""
import sys
from ..db import connect
from . import store

def main(a):
    from .supervisor import CMD
    c = connect(); cmd = a[0] if a else "status"
    if cmd in ("pause", "resume", "run") and (len(a) < 2 or a[1] not in CMD): sys.exit(f"which worker? one of: {', '.join(CMD)}")
    if cmd in ("pause", "resume"): store.put(c, f"pause:{a[1]}", cmd == "pause"); store.incident(c, "operator", "info", f"{cmd} {a[1]}"); print("ok")
    elif cmd == "run": print("queued" if store.enqueue(c, a[1], "asked by operator") else "already queued or running")
    elif cmd == "incidents":
        for r in c.execute("SELECT utc, severity, probe, action, result FROM incidents ORDER BY id DESC LIMIT ?", (int(a[1]) if len(a) > 1 else 20,)): print(*r)
    elif cmd == "status":
        from .web import overall, status
        s = status(c); print(overall(s)[1], "| release", s["release"], "|", s["throughput"]["last_hour"], "stars in the last hour")
        for j in s["jobs"]: print(f"  {j['kind']:13}{'paused' if j.get('paused') else j['state']:10}{j.get('progress') or j.get('note') or ''}")
        for h in s["health"]: print(f"  {h['probe']:13}{'ok' if h['ok'] else 'unknown' if h['ok'] is None else 'FAIL':10}{h['value']} {h['detail']}")
    else: sys.exit(__doc__)

if __name__ == "__main__": main(sys.argv[1:])
