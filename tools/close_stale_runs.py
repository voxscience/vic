"""Close run-registry rows whose process has ended without closing them. Status 'aborted'. Live processes are left alone.
The v3 supervisor does this by itself."""
import sys as _s, pathlib as _p; _s.path.insert(0, str(_p.Path(__file__).resolve().parents[1]))
from vic.db import connect
from vic.ops.store import close_dead_runs
print("closed", close_dead_runs(connect()), "runs")
