"""Trust standard (decision 0060) status for the dashboard and the systems engineering document.

  trust_status.py record <test> pass|fail|open "<evidence: file, commit or log line>"   append a result (never edits old ones)
  trust_status.py                                                                     recompute state/trust_status.json

A test counts as passed only through a recorded result that names its evidence. Results are appended to
state/trust_results.jsonl; the newest result per test decides."""
import json, os, sys, time, pathlib
ROOT = pathlib.Path(os.environ.get("VIC_ROOT", "/var/lib/vic")); STATE = ROOT / "state"
TESTS = ["A1", "A2", "A3", "A4", "A5", "A6", "B1", "B2", "B3", "B4", "B5", "C1", "C2", "C3", "C4", "C5", "C6", "D1"]
# Decision 0090 (R Carter, 2026-12-24): B5 and C6 are taken out of the scored standard (not in our control: Zenodo hold, outside
# reviewers). They are still listed, marked deferred, and their recorded results are kept.
DEFERRED = ["B5", "C6"]
SCORED = [t for t in TESTS if t not in DEFERRED]
LOG = STATE / "trust_results.jsonl"

def results():
    out = {}
    if LOG.exists():
        for line in LOG.read_text().splitlines():
            r = json.loads(line); out[r["test"]] = r
    return out

def status(extra=None):
    r = results()
    s = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), total=len(SCORED),
             passed=sum(r.get(t, {}).get("result") == "pass" for t in SCORED),
             tests={t: r.get(t, dict(result="open")) for t in SCORED},
             deferred={t: r.get(t, dict(result="open")) for t in DEFERRED},
             calib_fp_top=(r.get("B1", {}).get("metrics") or {}).get("fp_top"),
             unexplained_losses=(r.get("A1", {}).get("metrics") or {}).get("unexplained"))
    tmp = STATE / "trust_status.json.tmp"; tmp.write_text(json.dumps(s, indent=1)); os.replace(tmp, STATE / "trust_status.json")
    return s

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "record":
        test, result, evidence = a[1], a[2], a[3]
        assert test in TESTS and result in ("pass", "fail", "open") and evidence.strip(), "usage: record <test> pass|fail|open <evidence>"
        metrics = json.loads(a[4]) if len(a) > 4 else None
        with open(LOG, "a") as f:
            f.write(json.dumps(dict(test=test, result=result, evidence=evidence, metrics=metrics,
                                    utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))) + "\n")
    s = status(); print(f"trust standard: {s['passed']} of {s['total']} tests passing")
