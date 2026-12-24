"""Vic configuration: paths and resource limits here; scientific settings in config/vic.toml.

The TOML file is the single source of method settings. Its canonical JSON hash (settings_hash) is stored with
every run, so any result can be matched to the exact settings that produced it."""
from pathlib import Path
import json, hashlib, os, re, tomllib

# data home: state/, outbox/, candidates/ (shared by all checkouts)
ROOT = Path(os.environ.get("VIC_ROOT") or (r"C:\Vic" if os.name == "nt" else "/var/lib/vic"))
CODE = Path(__file__).resolve().parents[1]        # this checkout: production C:\Vic or the dev worktree
STATE = ROOT / "state"
CAND = ROOT / "candidates"
DB = STATE / "vic.db"
LOG = STATE / "hunt.log"
SETTINGS_FILE = CODE / "config" / "vic.toml"
TRI_PY = Path(os.environ.get("VIC_TRI_PYTHON") or (ROOT / ".venv-tri" / "Scripts" / "python.exe" if os.name == "nt"
              else "/opt/vic/venv-tri/bin/python"))   # Python 3.11 environment for TRICERATOPS

def vpath(rel=""):
    """Path under the data home, as a string (tools)."""
    return str(ROOT / rel) if rel else str(ROOT)

def localize(path):
    """The database holds absolute paths written on Windows (C:\\Vic\\candidates\\...); map them to this ROOT."""
    if path is None: return None
    m = re.match(r"^[A-Za-z]:[\\/]+Vic[\\/]+(.*)$", str(path))
    return str(ROOT / m.group(1).replace("\\", "/")) if m and os.name != "nt" else str(path)

# Disk: never let free space fall below this (bytes). Raw light curves are never written to disk.
DISK_FLOOR = 15 * 2**30
# RAM: stop prefetching when available memory is below this.
RAM_FLOOR = 6 * 2**30       # capped at 15% of the machine memory: ops/platform.py
DOWNLOAD_THREADS = 12      # concurrent MAST downloads (I/O bound)
PREFETCH_STARS = 24        # stars held in memory waiting for the GPU
BATCH_QUERY = 40           # TICs per MAST product query

with open(SETTINGS_FILE, "rb") as _fh:
    SETTINGS = tomllib.load(_fh)

# Trial switches (gate experiments only): VIC_TRIAL_SWITCHES=name1,name2 turns those phase switches on for
# this process. They are written into SETTINGS, so the settings hash and every run record show the trial; a
# production hunt refuses to start with any set (provenance.Run), and a trial gate never certifies production.
TRIAL_SWITCHES = sorted(s.strip() for s in os.environ.get("VIC_TRIAL_SWITCHES", "").split(",") if s.strip())
for _name in TRIAL_SWITCHES:
    _sec = next((s for s in ("phase1", "phase2", "phase3", "phase4", "phase5") if _name in SETTINGS.get(s, {})), None)
    if _sec is None and _name == "glitch_veto": SETTINGS["glitch_veto"]["enabled"] = True; continue
    if _sec is None: raise KeyError(f"unknown trial switch {_name!r}")
    SETTINGS[_sec][_name] = True
if TRIAL_SWITCHES: SETTINGS["trial_switches"] = TRIAL_SWITCHES

def settings_hash():
    return hashlib.sha256(json.dumps(SETTINGS, sort_keys=True).encode()).hexdigest()[:16]

_s, _c = SETTINGS["search"], SETTINGS["candidate"]
BIN_MIN = float(_s["bin_min"])
DETREND_WINDOW_D = float(_s["detrend_window_d"])
PMIN_D = float(_s["pmin_d"])
PMAX_D = float(_s["pmax_d"])
OVERSAMPLE = int(_s["oversample"])
MAX_SIGNALS = int(_s["max_signals"])
SNR_THRESHOLD = float(_s["snr_threshold"])
SDE_THRESHOLD = float(_s["sde_threshold"])
SINGLE_SNR = float(_s["single_snr"])
# Transit mask half-width as a multiple of half the fitted box duration (vet.mask f). 1.5 since v1 (no source); decision 0093
# develops it (A2: residuals of deep transits survive a 1.5x mask). VIC_BENCH_MASK_FACTOR overrides it for benchmarks
# only and is refused against the live data folder.
MASK_FACTOR = float(_s.get("mask_factor", 1.5))
if any(SETTINGS[sec].get("mask_wide_0093") for sec in ("phase1", "phase2", "phase3", "phase4", "phase5")):
    MASK_FACTOR = 3.0        # decision 0093: mask 3 x box duration (development: CP/KP mask-residual demotions 13 -> 3 of 286)
if os.environ.get("VIC_BENCH_MASK_FACTOR"):
    assert str(ROOT).rstrip("/") != "/var/lib/vic", "bench override refused on the live data folder"
    MASK_FACTOR = float(os.environ["VIC_BENCH_MASK_FACTOR"])
CAND_SNR = float(_c["snr"])
CAND_SDE = float(_c["sde"])
CAND_MIN_TRANSITS = int(_c["min_transits"])
MIN_TRANSITS = 2
TRUTH = SETTINGS["truth_meter"]
SWITCHES = {k: v for sec in ("phase1", "phase2", "phase3", "phase4", "phase5") for k, v in SETTINGS[sec].items()}
SWITCHES["glitch_veto"] = SETTINGS["glitch_veto"]["enabled"]
SAFE_RUN_MIN, PINK_SNR = float(SETTINGS["phase1"]["safe_run_min"]), float(SETTINGS["phase1"]["pink_snr"])
PINK_SDE, PINK_ALONE = float(SETTINGS["phase1"]["pink_sde"]), float(SETTINGS["phase1"]["pink_alone"])
PINK_FILL = float(SETTINGS["phase1"]["pink_fill"])
PMAX_CAP_D, ALIAS_GAIN = float(SETTINGS["phase3"]["pmax_cap_d"]), float(SETTINGS["phase3"]["alias_gain"])
DUO_SNR, DUO_WINDOW_D = float(SETTINGS["phase5"]["duo_snr"]), float(SETTINGS["phase5"]["duo_window_d"])
