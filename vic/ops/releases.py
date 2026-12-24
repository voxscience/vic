"""Releases: /opt/vic/releases/<sha> (git worktrees) and the 'current' symlink the service runs from.

  python -m vic.ops.releases deploy <commit>     check out, require a passed gate, switch 'current'
  python -m vic.ops.releases rollback            switch to the previous gated release
  python -m vic.ops.releases list
Database migrations only ever add tables and columns, so an older release runs on a newer database. The Python
environment is shared by all releases."""
import json, os, pathlib, subprocess, sys, time

HOME = pathlib.Path(os.environ.get("VIC_HOME", "/opt/vic"))
REL, CUR, HIST = HOME / "releases", HOME / "current", HOME / "releases" / "history.jsonl"

def _git(*a, cwd=None):
    r = subprocess.run(["git", "-C", str(cwd or HOME / "src"), *a], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(f"git {a[0]}: {r.stderr.strip()[-300:]}")
    return r.stdout.strip()

def current():
    return CUR.resolve().name if CUR.is_symlink() else None

def gated(path):
    """Did the gate pass for exactly this scientific code? (tools/gate_status.py of that release)"""
    return subprocess.run([sys.executable, str(path / "tools" / "gate_status.py")], capture_output=True).returncode == 0

def history():
    return [json.loads(l) for l in open(HIST)] if HIST.exists() else []

def switch(sha, why):
    if not (REL / sha).is_dir(): raise RuntimeError(f"no release {sha}")
    tmp = HOME / f".current.{os.getpid()}"
    if tmp.is_symlink(): tmp.unlink()
    tmp.symlink_to(REL / sha); old = current(); os.replace(tmp, CUR)        # atomic
    with open(HIST, "a") as fh: fh.write(json.dumps(dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), sha=sha, was=old, why=why)) + "\n")

def deploy(commit, allow_ungated=False):
    sha = _git("rev-parse", "--verify", commit + "^{commit}"); REL.mkdir(parents=True, exist_ok=True); d = REL / sha
    if not d.exists(): _git("worktree", "add", "--detach", str(d), sha)
    if not allow_ungated and not gated(d): raise RuntimeError(f"{sha[:12]}: no passed gate for this code; run tools/gate.py first")
    switch(sha, "deploy"); return sha

def previous_gated(bad=()):
    """Most recently used other release that still exists and passed the gate."""
    cur = current()
    for h in reversed(history()):
        for sha in (h["sha"], h.get("was")):
            if sha and sha != cur and sha not in bad and (REL / sha).is_dir() and gated(REL / sha): return sha
    return None

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["deploy"]: print("current ->", deploy(a[1], "--allow-ungated" in a))
    elif a[:1] == ["rollback"]:
        t = previous_gated()
        if not t: sys.exit("no earlier gated release")
        switch(t, "manual rollback"); print("current ->", t)
    else:
        for h in history(): print(h)
        print("current:", current())
