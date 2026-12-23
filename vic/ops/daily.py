"""Daily job: manifest chain, VETTED tier report, flag costs, funnel audit. One failing step does not stop the others."""
import subprocess, sys
from ..config import CODE
from .store import Heart

STEPS = ("manifest_chain.py", "vetted.py", "flag_cost.py", "audit_funnel.py")

def main():
    heart, bad = Heart(), []
    for s in STEPS:
        heart.beat(s, force=True)
        r = subprocess.run([sys.executable, "-W", "ignore", str(CODE / "tools" / s)], capture_output=True, text=True, timeout=1500)
        print(f"--- {s}: exit {r.returncode}\n{(r.stdout + r.stderr)[-1500:]}", flush=True)
        if r.returncode: bad.append(s)
    if bad: sys.exit(1)

if __name__ == "__main__": main()
