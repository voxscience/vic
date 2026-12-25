"""Trust test C5: the README's headline numbers are recomputed from the public data files by tools/reproduce.py."""
import pathlib, subprocess, sys


def test_reproduce_script_matches_readme_numbers():
    root = pathlib.Path(__file__).resolve().parents[1]
    r = subprocess.run([sys.executable, str(root / "tools" / "reproduce.py")], capture_output=True, text=True, cwd=root)
    assert r.returncode == 0, r.stdout + r.stderr
