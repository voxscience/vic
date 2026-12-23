"""The few operating-system facts Vic needs, for Linux and Windows."""
import os, pathlib, shutil, tomllib
from ..config import CODE, ROOT, RAM_FLOOR

with open(CODE / "config" / "ops.toml", "rb") as _fh:
    OPS = tomllib.load(_fh)
_local = ROOT / "ops.local.toml"            # per-machine overrides, outside git
if _local.exists():
    with open(_local, "rb") as _fh:
        for _k, _v in tomllib.load(_fh).items():
            OPS[_k] = {**OPS.get(_k, {}), **_v} if isinstance(_v, dict) else _v

def memory():
    """(available, total) bytes."""
    if os.name == "nt":
        import ctypes
        class M(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + \
                       [(n, ctypes.c_ulonglong) for n in ("total", "avail", "a", "b", "c", "d", "e")]
        m = M(); m.dwLength = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.avail, m.total
    kv = {l.split(":")[0]: int(l.split()[1]) * 1024 for l in open("/proc/meminfo") if ":" in l}
    return kv["MemAvailable"], kv["MemTotal"]

def ram_floor():
    return min(RAM_FLOOR, OPS["floors"]["ram_gib"] * 2**30, 0.15 * memory()[1])

def disk_free():
    """Free bytes on the data disk. Also checks the backup disk."""
    free = shutil.disk_usage(ROOT).free
    return free

def pid_alive(pid, needles=("vic", "gate.py", "fap_star.py", "pytest")):
    """Is this pid a live Vic process? (Checks the command line: pids are reused.)"""
    if not pid: return False
    if os.name == "nt":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
        if not h: return False
        code = ctypes.c_ulong(); ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code)); ctypes.windll.kernel32.CloseHandle(h)
        return code.value == 259
    try:
        if pathlib.Path(f"/proc/{int(pid)}/stat").read_text().rsplit(")", 1)[1].split()[0] == "Z": return False
        cmd = pathlib.Path(f"/proc/{int(pid)}/cmdline").read_bytes().decode(errors="replace")
        return any(x in cmd for x in needles)
    except (OSError, IndexError, ValueError):
        return False
