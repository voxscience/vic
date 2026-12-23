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

@pytest.mark.parametrize("p", live_scripts(".sh") + [OPS / "actlog"], ids=lambda p: str(p.relative_to(OPS)))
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
    assert s["passed"] == 0 and s["total"] == 17 and s["tests"]["A5"]["evidence"] == "gate Y"
