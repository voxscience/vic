"""Run registry, structured logs, code-version guard and W3C PROV export (council report, section
'Logging, provenance and audit', controls 1-3).

Every process that produces results opens a Run:
    with Run("hunt") as run:
        run.log("candidate", tic=..., period=...)
        run.count("stars_done")
A Run records start/end (UTC), code version and commit, settings hash, counts and exit status in the `runs`
table; every event goes as one JSON line to state/logs/YYYY-MM-DD.jsonl with run_id and commit; on exit a
PROV-JSON document (entities = outputs, activity = the run, agents = software + operator) is written to
state/prov/<run_id>.json.

Code-version guard: a Run refuses to start when the working tree has uncommitted changes to tracked code,
unless VIC_DEV=1 (development only; such runs are marked dev=1 and excluded from results)."""
import json, os, subprocess, time, uuid, hashlib, traceback, sys
from .config import CODE as ROOT, STATE, settings_hash, SETTINGS   # git state of the checkout that is running
from . import __version__

LOGS = STATE / "logs"; PROV = STATE / "prov"
OPERATOR = "R Carter"

def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

def git_state():
    def g(*a):
        return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    commit = g("rev-parse", "HEAD")
    dirty = bool(g("status", "--porcelain", "--untracked-files=no"))
    return commit, dirty, g("rev-parse", "--abbrev-ref", "HEAD")

class CodeNotCommitted(RuntimeError):
    pass

class Run:
    def __init__(self, kind, note=""):
        self.kind, self.note = kind, note
        self.id = f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{kind}-{uuid.uuid4().hex[:6]}"
        self.commit, self.dirty, self.branch = git_state()
        self.dev = os.environ.get("VIC_DEV") == "1"
        self.counts, self.outputs = {}, []
        if self.dirty and not self.dev:
            raise CodeNotCommitted("uncommitted changes to tracked code: commit them, or set VIC_DEV=1 for a "
                                   "development run (excluded from results)")
        from .config import TRIAL_SWITCHES
        if TRIAL_SWITCHES and kind in ("hunt", "review"):
            raise CodeNotCommitted(f"trial switches {TRIAL_SWITCHES} are for gate experiments only, not production {kind}")
        if TRIAL_SWITCHES:
            self.note = (self.note + " " if self.note else "") + "trial: " + ",".join(TRIAL_SWITCHES)

    def __enter__(self):
        from .db import connect
        LOGS.mkdir(parents=True, exist_ok=True); PROV.mkdir(parents=True, exist_ok=True)
        self.c = connect()
        self.started = utc()
        self.c.execute("INSERT INTO runs(run_id, kind, started_utc, version, commit_sha, branch, dirty, dev, settings_hash, "
                       "note, pid) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (self.id, self.kind, self.started, __version__, self.commit, self.branch, int(self.dirty),
                        int(self.dev), settings_hash(), self.note, os.getpid()))
        self.log("run_start", argv=sys.argv, settings=SETTINGS)
        return self

    def log(self, event, **kw):
        rec = dict(utc=utc(), run_id=self.id, kind=self.kind, commit=self.commit[:12], event=event, **kw)
        with open(LOGS / f"{time.strftime('%Y-%m-%d', time.gmtime())}.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, default=str) + "\n")

    def count(self, key, n=1):
        self.counts[key] = self.counts.get(key, 0) + n

    def output(self, path, role="result"):
        p = str(path)
        h = hashlib.sha256(open(p, "rb").read()).hexdigest() if os.path.isfile(p) else None
        self.outputs.append(dict(path=p, sha256=h, role=role))

    def __exit__(self, et, ev, tb):
        clean = et is None or et is KeyboardInterrupt or (et is SystemExit and not getattr(ev, "code", 0))   # a requested stop is ok
        status = "ok" if clean else "error"
        err = None if clean else "".join(traceback.format_exception(et, ev, tb))[-2000:]
        ended = utc()
        self.c.execute("UPDATE runs SET ended_utc=?, status=?, counts=?, error=? WHERE run_id=?",
                       (ended, status, json.dumps(self.counts), err, self.id))
        self.log("run_end", status=status, counts=self.counts, error=err)
        prov = {"prefix": {"vic": "https://vic.local/ns#", "prov": "http://www.w3.org/ns/prov#"},
                "activity": {f"vic:{self.id}": {"prov:type": f"vic:{self.kind}", "prov:startTime": self.started,
                                                 "prov:endTime": ended, "vic:status": status,
                                                 "vic:settingsHash": settings_hash(), "vic:counts": self.counts}},
                "agent": {f"vic:software-{self.commit[:12]}": {"prov:type": "prov:SoftwareAgent",
                                                                "vic:version": __version__, "vic:commit": self.commit},
                          "vic:operator": {"prov:type": "prov:Person", "vic:name": OPERATOR}},
                "wasAssociatedWith": {"_:a1": {"prov:activity": f"vic:{self.id}", "prov:agent": f"vic:software-{self.commit[:12]}"},
                                      "_:a2": {"prov:activity": f"vic:{self.id}", "prov:agent": "vic:operator"}},
                "entity": {f"vic:file-{i}": {"vic:path": o["path"], "vic:sha256": o["sha256"], "vic:role": o["role"]}
                           for i, o in enumerate(self.outputs)},
                "wasGeneratedBy": {f"_:g{i}": {"prov:entity": f"vic:file-{i}", "prov:activity": f"vic:{self.id}"}
                                   for i in range(len(self.outputs))}}
        (PROV / f"{self.id}.json").write_text(json.dumps(prov, indent=1, default=str))
        return False
