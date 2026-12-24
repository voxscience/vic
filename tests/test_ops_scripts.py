"""ops/ (G1, systems engineering doc): the scripts that drive scheduled grading, measurements, reports and publishing are
versioned and tested like the pipeline. Every script parses; the publishing safety guards behave."""
import os, sys, json, subprocess, pathlib, importlib.util, pytest
OPS = pathlib.Path(__file__).resolve().parents[1] / "ops"
PY = sys.executable

def live_scripts(suffix):
    return sorted(p for p in OPS.rglob(f"*{suffix}") if "archive" not in p.parts and "overlay" not in p.parts)

@pytest.mark.parametrize("p", live_scripts(".py"), ids=lambda p: str(p.relative_to(OPS)))
def test_python_scripts_compile(p):
    compile(p.read_text(), str(p), "exec")

@pytest.mark.parametrize("p", live_scripts(".sh") + [OPS / "actlog", OPS / "jobrun"], ids=lambda p: str(p.relative_to(OPS)))
def test_shell_scripts_parse(p):
    assert subprocess.run(["bash", "-n", str(p)], capture_output=True).returncode == 0

def test_zenodo_tool_never_publishes(monkeypatch):
    spec = importlib.util.spec_from_file_location("zapi", OPS / "publish" / "zenodo_api.py"); z = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(z)
    for action in ("publish", "discard", "edit", "newversion"):
        with pytest.raises(SystemExit, match="REFUSED"):
            z._req("POST", f"https://zenodo.org/api/deposit/depositions/1/actions/{action}")

def test_trust_status_needs_evidence_and_counts_newest(tmp_path):
    env = dict(os.environ, VIC_ROOT=str(tmp_path)); (tmp_path / "state").mkdir(); T = str(OPS / "trust" / "trust_status.py")
    assert subprocess.run([PY, T, "record", "A5", "pass", " "], env=env, capture_output=True).returncode != 0      # no evidence: refused
    subprocess.run([PY, T, "record", "A5", "pass", "gate X"], env=env, check=True, capture_output=True)
    subprocess.run([PY, T, "record", "A5", "fail", "gate Y"], env=env, check=True, capture_output=True)
    s = json.loads((tmp_path / "state" / "trust_status.json").read_text())
    assert s["passed"] == 0 and s["total"] == 16 and set(s["deferred"]) == {"B5", "C6"} and s["tests"]["A5"]["evidence"] == "gate Y"

def test_actlog_and_jobrun_write_machine_lines(tmp_path):
    env = dict(os.environ, VIC_LOG_DIR=str(tmp_path))
    subprocess.run([str(OPS / "actlog"), "did a thing", "it worked", "test"], env=env, check=True)
    a = json.loads((tmp_path / "activity.jsonl").read_text().splitlines()[-1])
    assert a["what"] == "did a thing" and a["result"] == "it worked" and a["kind"] == "test"
    assert "did a thing | it worked" in (tmp_path / "activity.log").read_text()
    assert subprocess.run([str(OPS / "jobrun"), "ok-job", "true"], env=env).returncode == 0
    assert subprocess.run([str(OPS / "jobrun"), "bad-job", "false"], env=env).returncode == 1
    ev = [json.loads(l) for l in (tmp_path / "jobs.jsonl").read_text().splitlines()]
    assert [(e["job"], e["event"], e.get("exit")) for e in ev] == [("ok-job", "start", None), ("ok-job", "end", 0), ("bad-job", "start", None), ("bad-job", "end", 1)]
    assert "Error: job bad-job exited with code 1" in (tmp_path / "activity.log").read_text()
