"""Exit 0 if the current commit may run in production, else 1 (used by run_forever.ps1 before starting the hunt).

A commit may run if a gate result in state/gate/ PASSED for a commit whose scientific code is identical:
no difference under vic/ or config/ between that commit and HEAD. Changes only to docs, tests, tools,
README, CHANGELOG or CITATION do not need a new gate."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.config import vpath
import json, os, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]

def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)

head = git("rev-parse", "HEAD").stdout.strip()
dirty = git("status", "--porcelain", "--untracked-files=no", "--", "vic", "config").stdout.strip()
if dirty:
    print("scientific code has uncommitted changes"); sys.exit(1)
passed = []
DATA = pathlib.Path(os.environ.get("VIC_ROOT") or (vpath("") if os.name == "nt" else "/var/lib/vic"))
for p in sorted((DATA / "state" / "gate").glob("*.json")):
    if p.name.startswith("baseline"): continue
    g = json.load(open(p))
    if g.get("trial_switches"): continue          # trial gates test settings that are not committed
    if g.get("passed"): passed.append(g["commit"])
for c in reversed(passed):
    if c == head or git("diff", "--quiet", c, head, "--", "vic", "config").returncode == 0:
        print(f"OK: scientific code identical to gated commit {c[:12]}"); sys.exit(0)
print(f"no passing gate for the scientific code at {head[:12]}: run tools\\gate.py"); sys.exit(1)
